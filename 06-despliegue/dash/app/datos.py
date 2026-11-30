"""Datos resumidos del tablero (los genera la sección 10 del notebook) y constantes de presentación."""
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull

DATOS = Path(__file__).resolve().parent / "datos"

anuncios = pd.read_csv(DATOS / "anuncios.csv")
prueba = pd.read_csv(DATOS / "prueba_modelos.csv")
prueba_top = pd.read_csv(DATOS / "prueba_top.csv")
camino_r2 = pd.read_csv(DATOS / "camino_r2.csv")
efectos_ridge = pd.read_csv(DATOS / "efectos_ridge.csv")
resenas_mes = pd.read_csv(DATOS / "resenas_mes.csv", dtype={"grupo": str})
disponibilidad_mes = pd.read_csv(DATOS / "disponibilidad_mes.csv", dtype={"grupo": str})

ICONOS = {"Opportunity to Charge More": "▼", "Competitive": "●", "Too High": "▲"}
TEXTO_ALERTA = {"Opportunity to Charge More": "Puede cobrar más", "Competitive": "Precio competitivo", "Too High": "Precio alto"}
ORDEN_ALERTAS = list(ICONOS)

# ------------------------------------------------------------------ nombres en español
SEGMENTOS_ES = {
    "Entire home": "Casa completa", "Entire guesthouse": "Casa de huéspedes", "Entire rental unit": "Apartamento completo",
    "Entire guest suite": "Suite de huéspedes", "Otro completo": "Otro alojamiento completo",
    "Habitación privada o compartida": "Habitación privada o compartida",
}
SERVICIOS = {
    "am_kitchen": "Cocina", "am_workspace": "Espacio de trabajo", "am_coffee_maker": "Cafetera",
    "am_air_conditioning": "Aire acondicionado", "am_heating": "Calefacción", "am_fireplace": "Chimenea",
    "am_dryer": "Secadora", "am_dishwasher": "Lavavajillas", "am_bathtub": "Tina", "am_pool": "Piscina",
    "am_hot_tub": "Jacuzzi", "am_patio_balcony": "Patio o balcón", "am_backyard": "Jardín trasero",
    "am_bbq_grill": "Parrilla BBQ", "am_outdoor_dining": "Comedor exterior", "am_fire_pit": "Fogata",
    "am_garden": "Jardín", "am_ev_charger": "Cargador eléctrico", "am_self_check_in": "Auto check-in",
    "am_gym": "Gimnasio", "am_sound_system": "Equipo de sonido", "am_beach_access": "Acceso a playa",
    "am_mountain_view": "Vista a montañas", "am_city_view": "Vista a la ciudad", "am_crib": "Cuna",
    "am_pets_allowed": "Se admiten mascotas", "am_long_term_stays": "Estadías largas",
}
VARIABLES = {"price_num": "Precio", "accommodates": "Huéspedes", "bedrooms": "Habitaciones", "bathrooms": "Baños",
             "bathroom_shared": "Baño compartido", "amenities_count": "Total de servicios", "quote_nights": "Noches mínimas",
             "latitude": "Latitud", "longitude": "Longitud", **SERVICIOS}
SERVICIOS_INICIALES = ["am_kitchen", "am_workspace", "am_coffee_maker", "am_air_conditioning", "am_heating",
                       "am_dryer", "am_patio_balcony", "am_outdoor_dining", "am_self_check_in"]

anuncios["segmento_es"] = anuncios["segmento"].map(SEGMENTOS_ES)
anuncios["hab_tramo"] = anuncios["bedrooms"].clip(upper=5).astype(int)
VECINDARIOS = sorted(anuncios["neighbourhood_model"].unique())
TIPOS = sorted(anuncios["property_type_model"].unique())
SEGMENTOS = list(SEGMENTOS_ES.values())
ZONAS = sorted(anuncios["zona"].unique())
def _nombre_zona(z, largo_max=34):
    """Etiqueta corta de una zona: sus vecindarios más frecuentes, recortados para que quepan en una línea."""
    top = [re.sub(r"^Unincorporated\s+", "", v) for v in anuncios.loc[anuncios["zona"] == z, "neighbourhood_model"].value_counts().index[:2]]
    base = f"Zona {z} · "
    etiqueta = base + ", ".join(top)
    if len(etiqueta) > largo_max:                      # con dos vecindarios no cabe: se deja el principal
        etiqueta = base + top[0]
    return etiqueta if len(etiqueta) <= largo_max else etiqueta[:largo_max - 1] + "…"


NOMBRE_ZONA = {z: _nombre_zona(z) for z in ZONAS}
CENTROS_ZONA = anuncios.groupby("zona")[["latitude", "longitude"]].median()


def etiqueta_grupo(agrupar, valor):
    return NOMBRE_ZONA[int(valor)] if agrupar == "zona" else str(valor)


def opciones_grupo(agrupar):
    if agrupar == "zona":
        return [{"label": NOMBRE_ZONA[z], "value": int(z)} for z in ZONAS]
    return [{"label": v, "value": v} for v in VECINDARIOS]


def filtrar(segmentos=None, hab_min=None, hab_max=None, precio_min=None, precio_max=None):
    datos = anuncios
    if segmentos:
        datos = datos[datos["segmento_es"].isin(segmentos)]
    datos = datos[datos["bedrooms"].between(hab_min if hab_min is not None else 0, hab_max if hab_max is not None else np.inf)]
    datos = datos[datos["price_num"].between(precio_min or 0, precio_max or np.inf)]
    return datos


def por_grupo(datos, agrupar, seleccion, series):
    """Lista de (etiqueta, color, subconjunto) para los grupos elegidos; si no hay, toda la ciudad."""
    if not seleccion:
        return [("Toda la ciudad", series[0], datos)]
    return [(etiqueta_grupo(agrupar, v), series[i], datos[datos[agrupar] == v]) for i, v in enumerate(seleccion[:3])]


@lru_cache(maxsize=None)
def contorno(agrupar, valor):
    """Contorno redondeado (lat, lon) que encierra todos los anuncios de una zona o vecindario.

    Las zonas K-means se calcularon solo con latitud y longitud, así que cada zona es una región convexa:
    su envolvente convexa no se cruza con la de otra zona. Se le suma un círculo pequeño a cada vértice
    para redondear las esquinas y dejar un margen alrededor de los puntos.
    """
    g = anuncios[anuncios[agrupar] == valor]
    lat0 = float(g["latitude"].median())
    kx, ky = 111.32 * np.cos(np.radians(lat0)), 110.57          # grados -> km
    puntos = np.unique(np.c_[g["longitude"] * kx, g["latitude"] * ky].round(3), axis=0)
    extension = np.ptp(puntos, axis=0).max() if len(puntos) > 1 else 0.0
    radio = max(0.6, 0.035 * extension)
    angulos = np.linspace(0, 2 * np.pi, 32, endpoint=False)
    circulo = np.c_[np.cos(angulos), np.sin(angulos)] * radio
    try:
        vertices = puntos[ConvexHull(puntos).vertices]
    except Exception:                                            # menos de 3 puntos o todos en línea
        vertices = puntos
    nube = (vertices[:, None, :] + circulo[None, :, :]).reshape(-1, 2)
    poligono = nube[ConvexHull(nube).vertices]
    poligono = np.vstack([poligono, poligono[:1]])
    return tuple(poligono[:, 1] / ky), tuple(poligono[:, 0] / kx)


def pct_top(datos):
    validos = datos["top"].dropna()
    return validos.mean() * 100 if len(validos) else np.nan


MESES_ES = {1: "ene", 2: "feb", 3: "mar", 4: "abr", 5: "may", 6: "jun", 7: "jul", 8: "ago", 9: "sep", 10: "oct", 11: "nov", 12: "dic"}
MESES_LARGO = {1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
               9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"}


# ------------------------------------------------------------------ precio relativo e ingreso (análisis adicional)
_grupo = ["zona", "segmento", "hab_tramo_k"]
anuncios["hab_tramo_k"] = pd.cut(anuncios["bedrooms"], [-np.inf, 1, 2, 3, np.inf], labels=["0–1", "2", "3", "4+"]).astype(str)
_med = anuncios.groupby(_grupo)["price_num"].agg(["median", "size"])
_med_seg = anuncios.groupby(["segmento", "hab_tramo_k"])["price_num"].median()
_ref = anuncios.join(_med, on=_grupo)
anuncios["referencia_grupo"] = _ref["median"].where(_ref["size"] >= 10, anuncios.join(_med_seg.rename("m"), on=["segmento", "hab_tramo_k"])["m"])
anuncios["precio_relativo"] = anuncios["price_num"] / anuncios["referencia_grupo"]
anuncios["ingreso_anual"] = anuncios["price_num"] * anuncios["ocupacion"]
TRAMOS_RELATIVO = [0, 0.7, 0.9, 1.1, 1.3, np.inf]
NOMBRES_RELATIVO = ["< 70 %", "70–90 %", "90–110 %", "110–130 %", "> 130 %"]
anuncios["tramo_relativo"] = pd.cut(anuncios["precio_relativo"], TRAMOS_RELATIVO, labels=NOMBRES_RELATIVO)


def comparables(zona, segmento, tramo):
    """Anuncios de la misma zona K-means, tipo y tamaño (los que usa la alerta)."""
    return anuncios[(anuncios["zona"] == zona) & (anuncios["segmento"] == segmento) & (anuncios["hab_tramo_k"] == tramo)]
