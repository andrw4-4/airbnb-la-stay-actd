"""Carga los modelos serializados (exportados en la sección 10 del notebook) y hace las predicciones."""
import json
import os
from functools import lru_cache

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import joblib
import numpy as np
import pandas as pd

from app.config import settings

TRAMOS = [(-np.inf, 1, "0–1"), (1, 2, "2"), (2, 3, "3"), (3, np.inf, "4+")]


class Modelos:
    def __init__(self, carpeta):
        import tensorflow as tf

        self.info = json.loads((carpeta / "info_modelos.json").read_text(encoding="utf-8"))
        cargar_red = lambda nombre: tf.keras.models.load_model(carpeta / nombre, compile=False)
        self.red_precio = cargar_red("red_precio.keras")
        self.red_top = cargar_red("red_top.keras")
        self.red_nota = cargar_red("red_nota.keras")
        self.red_ocupacion = cargar_red("red_ocupacion.keras")
        self.prep_precio = joblib.load(carpeta / "prep_precio.joblib")
        self.prep_top = joblib.load(carpeta / "prep_top.joblib")
        self.zona_encoder = joblib.load(carpeta / "zona_encoder.joblib")
        self.precio_scaler = joblib.load(carpeta / "precio_scaler.joblib")
        self.kmeans = joblib.load(carpeta / "kmeans_zonas.joblib")
        self.mercado = pd.read_csv(carpeta / "mercado_zonas.csv").set_index(["zona", "tipo_segmento", "tramo_habitaciones"])
        self.medianas_segmento = pd.read_csv(carpeta / "medianas_segmento.csv").set_index(["tipo_segmento", "tramo_habitaciones"])["median"]
        # Modelo TEC (Ridge) y regla original del TEC
        self.ridge = joblib.load(carpeta / "ridge_tec.joblib")
        columnas_tec = self.info["alertas"]["columnas_tec"]
        self.tec_comparables = pd.read_csv(carpeta / "tec_comparables.csv").set_index(columnas_tec)
        self.tec_vecindarios = pd.read_csv(carpeta / "tec_vecindarios.csv").set_index("neighbourhood_model")["median"]
        self.features = self.info["base_features"]

    # ---------------------------------------------------------------- entradas
    def armar_frame(self, apto) -> pd.DataFrame:
        """Convierte la entrada del usuario en una fila con las 37 variables del modelo."""
        info = self.info
        fila = dict(info["valores_por_defecto"])
        fila.update({
            "neighbourhood_model": apto.vecindario,
            "property_type_model": apto.tipo_propiedad,
            "accommodates": apto.huespedes,
            "bedrooms": apto.habitaciones,
            "bathrooms": apto.banos,
            "bathroom_shared": int(apto.bano_compartido),
            "quote_nights": apto.noches_minimas,
        })
        centro = info["vecindarios"][apto.vecindario]
        fila["latitude"] = apto.latitud if apto.latitud is not None else centro["latitude"]
        fila["longitude"] = apto.longitud if apto.longitud is not None else centro["longitude"]
        # Servicios: 1 si el anuncio lo tiene, 0 si no
        for columna in [c for c in self.features if c.startswith("am_")]:
            fila[columna] = int(columna in apto.servicios)
        if apto.total_servicios is not None:
            fila["amenities_count"] = apto.total_servicios
        fila["amenities_count"] = max(fila["amenities_count"], sum(fila[c] for c in self.features if c.startswith("am_")))
        return pd.DataFrame([fila])[self.features]

    # ---------------------------------------------------------------- precio recomendado (red de regresión)
    def precio(self, frame: pd.DataFrame) -> np.ndarray:
        z = self.prep_precio.transform(frame).astype("float32")
        t = self.red_precio(z, training=False).numpy().ravel()
        return np.exp(t * self.info["precio"]["log_std"] + self.info["precio"]["log_mean"])

    def precio_ridge(self, frame: pd.DataFrame) -> np.ndarray:
        """Modelo TEC: Ridge (con log(precio) si así se eligió en el notebook)."""
        pred = self.ridge.predict(frame[self.features])
        return np.exp(pred) if self.info["ridge"]["objetivo"] == "log" else pred

    def _clase(self, ratio: float) -> str:
        reglas = self.info["alertas"]
        if ratio < reglas["limite_bajo"]:
            return "Opportunity to Charge More"
        if ratio > reglas["limite_alto"]:
            return "Too High"
        return "Competitive"

    # ---------------------------------------------------------------- regla original del TEC
    def alerta_tec(self, frame: pd.DataFrame, precio: float) -> dict:
        """Mediana de anuncios con el mismo vecindario, tipo, habitaciones y huéspedes (≥ 5); si no, la del vecindario."""
        reglas = self.info["alertas"]
        fila = frame.iloc[0]
        clave = (fila["neighbourhood_model"], fila["property_type_model"], float(fila["bedrooms"]), int(fila["accommodates"]))
        comparables = int(self.tec_comparables.loc[clave, "count"]) if clave in self.tec_comparables.index else 0
        if comparables >= reglas["min_comparables_tec"]:
            referencia, fuente = float(self.tec_comparables.loc[clave, "median"]), "grupo exacto"
        elif fila["neighbourhood_model"] in self.tec_vecindarios.index:
            referencia, fuente = float(self.tec_vecindarios.loc[fila["neighbourhood_model"]]), "todo el vecindario"
        else:
            referencia, fuente = reglas["tec_mediana_global"], "toda la ciudad"
        ratio = precio / referencia
        return {"comparables": comparables, "referencia": referencia, "fuente_referencia": fuente,
                "ratio": ratio, "alerta": self._clase(ratio)}

    # ---------------------------------------------------------------- regla del TEC con zonas K-means
    def segmento(self, frame: pd.DataFrame):
        tipo = frame["property_type_model"].iloc[0]
        room_type = self.info["room_type_por_tipo"].get(tipo, "")
        if tipo in self.info["tipos_completos"]:
            tipo_segmento = tipo
        elif room_type == "Entire home/apt":
            tipo_segmento = "Otro completo"
        else:
            tipo_segmento = "Habitación privada o compartida"
        habitaciones = frame["bedrooms"].iloc[0]
        tramo = next(etiqueta for bajo, alto, etiqueta in TRAMOS if bajo < habitaciones <= alto)
        return tipo_segmento, tramo

    def alerta(self, frame: pd.DataFrame, precio: float) -> dict:
        reglas = self.info["alertas"]
        zona = int(self.kmeans.predict(frame[["latitude", "longitude"]])[0])
        tipo_segmento, tramo = self.segmento(frame)
        clave = (zona, tipo_segmento, tramo)
        comparables = int(self.mercado.loc[clave, "count"]) if clave in self.mercado.index else 0
        if comparables >= reglas["min_comparables"]:
            referencia, fuente = float(self.mercado.loc[clave, "median"]), "zona y segmento"
        elif (tipo_segmento, tramo) in self.medianas_segmento.index:
            referencia, fuente = float(self.medianas_segmento.loc[(tipo_segmento, tramo)]), "segmento en toda la ciudad"
        else:
            referencia, fuente = self.info["mediana_ciudad"], "toda la ciudad"
        ratio = precio / referencia
        clase = self._clase(ratio)
        return {"zona": zona, "segmento": tipo_segmento, "tramo_habitaciones": tramo, "comparables": comparables,
                "referencia": referencia, "fuente_referencia": fuente, "ratio": ratio, "alerta": clase}

    # ---------------------------------------------------------------- TOP, nota y reservas (redes de la sección 9)
    def entradas_top(self, frame: pd.DataFrame, precio, ratio, zona) -> np.ndarray:
        precio, ratio, zona = np.atleast_1d(precio), np.atleast_1d(ratio), np.atleast_1d(zona)
        return np.hstack([
            self.prep_top.transform(frame[self.features]),
            self.precio_scaler.transform(np.c_[np.log(precio), np.log(ratio)]),
            self.zona_encoder.transform(pd.DataFrame({"zona": zona})),
        ]).astype("float32")

    def evaluar_top(self, frame, precio, ratio, zona):
        x = self.entradas_top(frame, precio, ratio, zona)
        prob = self.red_top(x, training=False).numpy().ravel()
        nota = self.red_nota(x, training=False).numpy().ravel() * self.info["nota"]["desviacion"] + self.info["nota"]["media"]
        noches = np.clip(self.red_ocupacion(x, training=False).numpy().ravel() * 365, 0, 365)
        return prob, nota, noches

    def camino_a_top(self, frame, precio, ratio, zona, max_pasos=4):
        """Agrega uno a uno el servicio que más sube la probabilidad de TOP, hasta llegar o hasta max_pasos."""
        umbral = self.info["top"]["umbral"]
        nombres = self.info["nombres_servicio"]
        actual = frame.copy()
        prob, nota, noches = self.evaluar_top(actual, precio, ratio, zona)
        inicio = {"probabilidad_top": float(prob[0]), "nota_esperada": float(nota[0]), "noches_esperadas": float(noches[0])}
        pasos = []
        while prob[0] < umbral and len(pasos) < max_pasos:
            faltan = [c for c in self.info["amenidades_cambiables"] if actual[c].iloc[0] == 0]
            if not faltan:
                break
            candidatos = pd.concat([actual] * len(faltan), ignore_index=True)
            for k, columna in enumerate(faltan):
                candidatos.loc[k, columna] = 1
            candidatos["amenities_count"] = candidatos["amenities_count"] + 1
            n = len(faltan)
            p, nt, oc = self.evaluar_top(candidatos, np.repeat(precio, n), np.repeat(ratio, n), np.repeat(zona, n))
            k = int(np.argmax(p))
            if p[k] <= prob[0] + 0.005:
                break
            actual = candidatos.iloc[[k]].reset_index(drop=True)
            prob, nota, noches = p[[k]], nt[[k]], oc[[k]]
            pasos.append({"agregar": nombres.get(faltan[k], faltan[k]), "columna": faltan[k],
                          "probabilidad_top": float(prob[0]), "nota_esperada": float(nota[0]), "noches_esperadas": float(noches[0])})
        return inicio, pasos, bool(prob[0] >= umbral)


@lru_cache(maxsize=1)
def modelos() -> Modelos:
    return Modelos(settings.MODELS_DIR)
