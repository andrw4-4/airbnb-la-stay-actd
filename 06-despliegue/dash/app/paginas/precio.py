"""Pestaña 2 · ¿Qué mueve el precio?: correlaciones, efecto de cada variable y precio por zona y tipo."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

import datos as D
from componentes import campo, grafica, tarjeta
from estilo import anotar_celdas, base, dec, ejes_precio, usd, vacia
from tema import t

TEMA = Input("tema", "data")
NUMERICAS = ["price_num", "accommodates", "bedrooms", "bathrooms", "bathroom_shared", "amenities_count", "quote_nights", *D.SERVICIOS]
EJES_X = {"accommodates": "Huéspedes", "bedrooms": "Habitaciones", "bathrooms": "Baños", "amenities_count": "Total de servicios",
          "quote_nights": "Noches mínimas"}
FRASES = {"bedrooms": "una habitación más", "bathrooms": "un baño más", "accommodates": "un huésped más"}


def layout():
    return html.Div([
        html.P("¿Qué características se asocian con un precio más alto? Las correlaciones dicen qué se mueve junto con el precio; el "
               "Modelo TEC (Ridge) dice cuánto cambia el precio con cada variable manteniendo todo lo demás igual.", className="intro"),
        html.Div([
            campo("Agrupar por", dcc.RadioItems([{"label": "Zona K-means", "value": "zona"}, {"label": "Vecindario", "value": "neighbourhood_model"}],
                                                "zona", id="p-agrupar", className="segmentado")),
            campo("Analizar", dcc.Dropdown(id="p-sel", placeholder="Toda la ciudad"), clase="ancho"),
            campo("Tipo de alojamiento", dcc.Dropdown(D.SEGMENTOS, [], id="p-seg", multi=True, placeholder="Todos")),
        ], className="filtros filtros-3 tarjeta"),
        html.Div([
            grafica("p-corr", "p-corr-t", "Correlación de Spearman entre el precio y las 9 variables que más se relacionan con él "
                    "(1 = suben juntas; −1 = una sube cuando la otra baja)."),
            grafica("p-efectos", "p-efectos-t", "Cambio % en el precio por cada unidad adicional (o por tener el servicio), según el Modelo TEC "
                    "(Ridge con log del precio) entrenado con toda la ciudad. Son asociaciones, no causas."),
            tarjeta(html.Div([html.Div([html.H3(id="p-disp-t", className="titulo-hallazgo"),
                                        html.P("Cada punto es un anuncio; la línea es la mediana del precio para cada valor.", className="subtitulo")]),
                              dcc.Dropdown([{"label": v, "value": k} for k, v in EJES_X.items()], "accommodates", id="p-x",
                                           clearable=False, className="selector-eje")], className="cabecera-grafica"),
                    dcc.Graph(id="p-disp", config={"displayModeBar": False})),
            grafica("p-calor", "p-calor-t", "Precio mediano por noche por zona K-means y tipo de alojamiento (en blanco: menos de 10 anuncios)."),
        ], className="graficas"),
    ])


@callback(Output("p-sel", "options"), Output("p-sel", "value"), Input("p-agrupar", "value"))
def opciones(agrupar):
    return D.opciones_grupo(agrupar), None


def _datos(agrupar, seleccion, segmentos):
    datos = D.filtrar(segmentos)
    return datos if seleccion is None else datos[datos[agrupar] == seleccion]


def _nombre(agrupar, seleccion):
    return "toda la ciudad" if seleccion is None else D.etiqueta_grupo(agrupar, seleccion)


@callback(Output("p-corr", "figure"), Output("p-corr-t", "children"), Input("p-agrupar", "value"), Input("p-sel", "value"),
          Input("p-seg", "value"), TEMA)
def correlaciones(agrupar, seleccion, segmentos, tema):
    c = t(tema)
    datos = _datos(agrupar, seleccion, segmentos)
    if len(datos) < 30:
        return vacia(tema, "Se necesitan al menos 30 anuncios"), "Muy pocos anuncios para calcular correlaciones"
    columnas = [x for x in NUMERICAS if datos[x].nunique() > 1]
    corr = datos[columnas].corr(method="spearman")
    top = corr["price_num"].drop("price_num").abs().sort_values(ascending=False).index[:9].tolist()
    orden = ["price_num"] + top
    m = corr.loc[orden, orden]
    nombres = [D.VARIABLES[x] for x in orden]
    texto = np.where(np.eye(len(orden), dtype=bool), "", np.vectorize(dec)(m.values))
    z = np.where(np.eye(len(orden), dtype=bool), np.nan, m.values)
    fig = go.Figure(go.Heatmap(z=z, x=nombres, y=nombres, zmin=-1, zmax=1, colorscale=c["divergente"], showscale=False, xgap=3, ygap=3,
                               hovertemplate="%{y} y %{x}: ρ = %{z:.2f}<extra></extra>"))
    anotar_celdas(fig, z, nombres, nombres, texto, c["divergente"], -1, 1)
    fig.update_yaxes(autorange="reversed", showline=False)
    fig.update_xaxes(side="top", tickangle=-35, showline=False)
    base(fig, tema, 430)
    principal = top[0]
    return fig, (f"En {_nombre(agrupar, seleccion)}, {D.VARIABLES[principal].lower()} es lo que más se mueve con el precio "
                 f"(ρ = {dec(corr.loc[principal, 'price_num'])})")


@callback(Output("p-efectos", "figure"), Output("p-efectos-t", "children"), TEMA)
def efectos(tema):
    c = t(tema)
    e = D.efectos_ridge.assign(nombre=lambda x: x["variable"].map(D.VARIABLES)).sort_values("cambio_pct")
    e = e[e["variable"] != "quote_nights"]
    e = pd.concat([e[e["cambio_pct"] < -1], e[e["cambio_pct"] > 0].tail(12)])
    positivos = e["cambio_pct"] > 0
    destacados = e.nlargest(3, "cambio_pct").index
    fig = go.Figure(go.Bar(x=e["cambio_pct"], y=e["nombre"], orientation="h",
                           marker_color=[c["primario"] if i in destacados else (c["secundario"] if p else c["contexto"])
                                         for i, p in zip(e.index, positivos)],
                           text=[f"{v:+.1f} %".replace(".", ",") for v in e["cambio_pct"]], textposition="outside", cliponaxis=False,
                           textfont=dict(color=c["texto_sec"]), hovertemplate="%{y}: %{x:+.1f} % en el precio<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=c["linea"], width=1))
    fig.update_xaxes(visible=False, range=[e["cambio_pct"].min() * 1.4, e["cambio_pct"].max() * 1.3])
    fig.update_yaxes(showline=False)
    base(fig, tema, 430)
    tamano = e[e["variable"].isin(list(FRASES))].iloc[-1]
    servicio = e[e["variable"].str.startswith("am_")].iloc[-1]
    return fig, (f"Manteniendo lo demás igual, {FRASES[tamano['variable']]} sube el precio ~{tamano['cambio_pct']:.0f} % y el servicio "
                 f"que más suma es {servicio['nombre'].lower()} (+{servicio['cambio_pct']:.0f} %)")


@callback(Output("p-disp", "figure"), Output("p-disp-t", "children"), Input("p-agrupar", "value"), Input("p-sel", "value"),
          Input("p-seg", "value"), Input("p-x", "value"), TEMA)
def dispersion(agrupar, seleccion, segmentos, x, tema):
    c = t(tema)
    ciudad = D.filtrar(segmentos)
    datos = _datos(agrupar, seleccion, segmentos)
    if not len(datos):
        return vacia(tema), "Sin datos"
    rng = np.random.default_rng(0)
    mover = (lambda s: s + rng.uniform(-0.28, 0.28, len(s))) if x != "amenities_count" else (lambda s: s)
    fig = go.Figure()
    if seleccion is not None:
        fig.add_trace(go.Scattergl(x=mover(ciudad[x]), y=ciudad["price_num"], mode="markers", name="Toda la ciudad",
                                   marker=dict(size=4, color=c["contexto"], opacity=0.5), hoverinfo="skip"))
    fig.add_trace(go.Scattergl(x=mover(datos[x]), y=datos["price_num"], mode="markers", name=_nombre(agrupar, seleccion),
                               marker=dict(size=5, color=c["primario"], opacity=0.35),
                               customdata=np.c_[datos["neighbourhood_model"], datos["segmento_es"]],
                               hovertemplate="%{customdata[0]} · %{customdata[1]}<br>$%{y:,.0f} por noche<extra></extra>"))
    med = datos.groupby(x)["price_num"].agg(["median", "size"])
    med = med[med["size"] >= 5]
    fig.add_trace(go.Scatter(x=med.index, y=med["median"], mode="lines+markers", name="Mediana", line=dict(color=c["secundario"], width=3),
                             marker=dict(size=7, color=c["secundario"], line=dict(color=c["superficie"], width=1.5)),
                             hovertemplate="Mediana con %{x}: $%{y:,.0f}<extra></extra>"))
    ejes_precio(fig.layout.yaxis)
    fig.update_xaxes(title=EJES_X[x])
    base(fig, tema, 420)
    if len(med) >= 2:
        pendiente = np.polyfit(med.index, np.log(med["median"]), 1)[0]
        return fig, f"Por cada {EJES_X[x].lower()[:-1] if EJES_X[x].endswith('s') else EJES_X[x].lower()} más, el precio mediano sube ~{(np.exp(pendiente) - 1) * 100:.0f} %"
    return fig, f"Precio según {EJES_X[x].lower()}"


@callback(Output("p-calor", "figure"), Output("p-calor-t", "children"), Input("p-seg", "value"), TEMA)
def calor(segmentos, tema):
    c = t(tema)
    datos = D.filtrar(segmentos)
    resumen = datos.groupby(["zona", "segmento_es"])["price_num"].agg(["median", "size"]).reset_index()
    resumen.loc[resumen["size"] < 10, "median"] = np.nan
    tabla = resumen.pivot(index="zona", columns="segmento_es", values="median")
    tabla = tabla.loc[tabla.median(axis=1).sort_values(ascending=False).index]
    tabla = tabla[tabla.median().sort_values(ascending=False).index]
    cortos = {"Casa completa": "Casa", "Casa de huéspedes": "Casa de<br>huéspedes", "Apartamento completo": "Apartamento",
              "Suite de huéspedes": "Suite de<br>huéspedes", "Otro alojamiento completo": "Otro<br>completo",
              "Habitación privada o compartida": "Habitación"}
    texto = np.vectorize(lambda v: "" if np.isnan(v) else usd(v))(tabla.values)
    nombres_zona = np.array([[D.NOMBRE_ZONA[z]] * tabla.shape[1] for z in tabla.index])
    columnas = [cortos.get(x, x) for x in tabla.columns]
    filas = [f"Zona {z}" for z in tabla.index]
    zlog = np.log(tabla.values)
    fig = go.Figure(go.Heatmap(z=zlog, x=columnas, y=filas, text=texto, customdata=nombres_zona,
                               colorscale=c["secuencial"], showscale=False, xgap=3, ygap=3,
                               hovertemplate="%{customdata}<br>%{x}: %{text}<extra></extra>"))
    anotar_celdas(fig, zlog, columnas, filas, texto, c["secuencial"])
    fig.update_yaxes(autorange="reversed", showline=False)
    fig.update_xaxes(side="top", showline=False)
    base(fig, tema, 430)
    zona_cara = tabla.median(axis=1).idxmax()
    gana = int((tabla.idxmax() == zona_cara).sum())
    return fig, (f"{D.NOMBRE_ZONA[zona_cara]} es la zona más cara: tiene la mediana más alta en {gana} de "
                 f"{int(tabla.notna().any().sum())} tipos de alojamiento")
