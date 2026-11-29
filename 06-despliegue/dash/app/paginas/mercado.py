"""Pestaña 1 · Mercado y precios: cuánto se cobra, dónde, qué precio conviene y cuándo hay más demanda."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, ctx, dcc, html

import datos as D
from componentes import campo, grafica, kpi, tarjeta
from estilo import base, dec, ejes_precio, pct, usd, vacia
from tema import t

TEMA = Input("tema", "data")
FILTROS = [Input("m-agrupar", "value"), Input("m-sel", "value"), Input("m-seg", "value"), Input("m-hab-min", "value"),
           Input("m-hab-max", "value"), Input("m-pmin", "value"), Input("m-pmax", "value"), TEMA]


def numero(id_, valor, minimo, maximo, paso, placeholder):
    return dcc.Input(id=id_, type="number", value=valor, min=minimo, max=maximo, step=paso, placeholder=placeholder,
                     debounce=True, className="numero")


def layout():
    return html.Div([
        html.P("¿Cuánto cobran los anuncios como el suyo, dónde y qué precio les funciona mejor? Elija hasta 3 zonas K-means o "
               "vecindarios para compararlos con toda la ciudad (la ciudad siempre va en gris).", className="intro"),
        html.Div([
            campo("Agrupar por", dcc.RadioItems([{"label": "Zona K-means", "value": "zona"},
                                                 {"label": "Vecindario", "value": "neighbourhood_model"}],
                                                "zona", id="m-agrupar", className="segmentado")),
            campo("Comparar (hasta 3)", dcc.Dropdown(id="m-sel", multi=True, placeholder="Toda la ciudad"), clase="ancho"),
            campo("Tipo de alojamiento", dcc.Dropdown(D.SEGMENTOS, [], id="m-seg", multi=True, placeholder="Todos")),
            campo("Habitaciones", html.Div([
                dcc.RangeSlider(0, 6, 1, value=[0, 6], id="m-hab-barra", marks={i: ("6+" if i == 6 else str(i)) for i in range(7)}),
                html.Div([numero("m-hab-min", 0, 0, 12, 1, "mín."), html.Span("a"), numero("m-hab-max", 12, 0, 12, 1, "máx.")], className="rango"),
            ])),
            campo("Precio por noche (USD)", html.Div([
                dcc.RangeSlider(0, 2000, 10, value=[0, 2000], id="m-precio-barra",
                                marks={0: "$0", 500: "$500", 1000: "$1.000", 1500: "$1.500", 2000: "$2.000+"}),
                html.Div([numero("m-pmin", 0, 0, 5000, 10, "mín."), html.Span("a"), numero("m-pmax", 5000, 0, 5000, 10, "máx.")], className="rango"),
            ])),
        ], className="filtros tarjeta"),
        html.Div(id="m-kpis"),
        html.Div([
            html.Div([
                html.Div([html.H3(id="m-mapa-t", className="titulo-hallazgo"),
                          html.P("Arrastre para moverse y use la rueda del mouse para acercarse. Elija una zona en «Comparar» "
                                 "para enfocarla: el mapa se acerca, dibuja su límite y oculta las demás. Sin selección, los "
                                 "números marcan el centro de cada zona K-means.", className="subtitulo")]),
                dcc.RadioItems([{"label": "Precio", "value": "precio"}, {"label": "Alerta de precio", "value": "alerta"},
                                {"label": "Selección", "value": "seleccion"}], "precio", id="m-color", className="segmentado"),
            ], className="cabecera-grafica"),
            dcc.Graph(id="m-mapa", config={"displayModeBar": False, "scrollZoom": True}),
        ], className="tarjeta"),
        html.Div([
            grafica("m-hist", "m-hist-t", "Distribución del precio por noche (% de anuncios de cada grupo, escala logarítmica)."),
            grafica("m-rango", "m-rango-t", "Precio por tipo de alojamiento: la barra va del percentil 25 al 75, el punto es la mediana "
                    "y la línea fina va del percentil 10 al 90."),
            grafica("m-relativo-ocup", "m-relativo-ocup-t", "Noches ocupadas al año (mediana) según cuánto cobra cada anuncio frente a la "
                    "mediana de anuncios de su misma zona, tipo y tamaño."),
            grafica("m-relativo-ing", "m-relativo-ing-t", "Ingreso anual estimado (precio por noche × noches ocupadas, mediana) según el "
                    "mismo precio relativo. Ojo: los que cobran más suelen tener ventajas que el grupo no capta (vista, diseño, reseñas)."),
            grafica("m-hab-g", "m-hab-t", "Precio mediano por noche según el número de habitaciones."),
            grafica("m-temporada", "m-temporada-t", "Reparto de las reseñas por mes del año (sep. 2023 – ago. 2026). Más reseñas = más "
                    "estadías. No se filtra por tipo ni precio."),
            grafica("m-disp", "m-disp-t", "% de noches que ya no están disponibles en los próximos meses (reservadas o bloqueadas por el "
                    "anfitrión). El calendario de Inside Airbnb no publica precios, por eso no hay historial de precio.", "ancha"),
        ], className="graficas"),
    ])


def _filtrados(segmentos, hab_min, hab_max, pmin, pmax):
    return D.filtrar(segmentos, hab_min, hab_max, pmin, pmax)


def _hover(df):
    return np.c_[df["neighbourhood_model"], df["segmento_es"], df["price_num"], df["zona"], df["alerta"].map(D.TEXTO_ALERTA)]


def _rgba(color, alfa):
    h = color.lstrip("#")
    return f"rgba({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alfa})"


def _encuadre(lats, lons, ancho=900, alto=460):
    """Centro y zoom para que el contorno quepa en el mapa (mosaicos de 512 px, proyección Mercator)."""
    def mercator(lat):
        return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(np.asarray(lat)) / 2)))
    lats, lons = np.asarray(lats), np.asarray(lons)
    dx = max(np.ptp(lons), 0.005)
    dy = max(float(mercator(lats.max()) - mercator(lats.min())), 0.005)
    zoom = min(np.log2(ancho * 360 / (512 * dx)), np.log2(alto * 360 / (512 * dy)))
    centro = dict(lat=float((lats.max() + lats.min()) / 2), lon=float((lons.max() + lons.min()) / 2))
    return centro, float(np.clip(zoom, 7.5, 14))


@callback(Output("m-hab-barra", "value"), Output("m-hab-min", "value"), Output("m-hab-max", "value"),
          Input("m-hab-barra", "value"), Input("m-hab-min", "value"), Input("m-hab-max", "value"))
def sincronizar_habitaciones(barra, minimo, maximo):
    # La barra y las casillas muestran lo mismo: lo que cambie el usuario manda
    if ctx.triggered_id == "m-hab-barra":
        return barra, barra[0], (12 if barra[1] >= 6 else barra[1])
    minimo = 0 if minimo is None else minimo
    maximo = 12 if maximo is None else maximo
    return [min(minimo, 6), min(maximo, 6)], minimo, maximo


@callback(Output("m-precio-barra", "value"), Output("m-pmin", "value"), Output("m-pmax", "value"),
          Input("m-precio-barra", "value"), Input("m-pmin", "value"), Input("m-pmax", "value"))
def sincronizar_precio(barra, minimo, maximo):
    if ctx.triggered_id == "m-precio-barra":
        return barra, barra[0], (5000 if barra[1] >= 2000 else barra[1])
    minimo = 0 if minimo is None else minimo
    maximo = 5000 if maximo is None else maximo
    return [min(minimo, 2000), min(maximo, 2000)], minimo, maximo


@callback(Output("m-sel", "options"), Output("m-sel", "value"), Input("m-agrupar", "value"), Input("m-sel", "value"))
def opciones(agrupar, seleccion):
    if ctx.triggered_id == "m-agrupar":
        return D.opciones_grupo(agrupar), []
    return D.opciones_grupo(agrupar), (seleccion or [])[:3]


@callback(Output("m-kpis", "children"), *FILTROS)
def indicadores(agrupar, seleccion, segmentos, hab_min, hab_max, pmin, pmax, tema):
    datos = _filtrados(segmentos, hab_min, hab_max, pmin, pmax)
    c = t(tema)
    filas = []
    for nombre, color, g in D.por_grupo(datos, agrupar, seleccion, c["series"]):
        if not len(g):
            continue
        dif = (g["price_num"].median() / datos["price_num"].median() - 1) * 100
        competitivo = (g["alerta"] == "Competitive").mean() * 100
        filas.append(html.Div([
            html.Div([html.Span(className="chip", style={"background": color}), html.B(nombre)], className="kpi-grupo"),
            kpi("Anuncios", f"{len(g):,}".replace(",", ".")),
            kpi("Precio mediano", usd(g["price_num"].median()), "referencia" if nombre == "Toda la ciudad" else f"{pct(dif, True)} frente a la ciudad"),
            kpi("Noches ocupadas al año", f"{g['ocupacion'].median():.0f}", "mediana"),
            kpi("Ingreso anual estimado", usd(g["ingreso_anual"].median()), "precio × noches, mediana"),
            kpi("Con precio competitivo", pct(competitivo), "±10 % de sus parecidos"),
            kpi("Son TOP", pct(D.pct_top(g)), "nota ≥ 4,95"),
        ], className="kpis fila-kpi"))
    return tarjeta(*filas) if filas else tarjeta(html.P("Sin anuncios con estos filtros."))


@callback(Output("m-mapa", "figure"), Output("m-mapa-t", "children"), *FILTROS, Input("m-color", "value"))
def mapa(agrupar, seleccion, segmentos, hab_min, hab_max, pmin, pmax, tema, colorear):
    datos = _filtrados(segmentos, hab_min, hab_max, pmin, pmax)
    c = t(tema)
    fig = go.Figure()
    plantilla = ("<b>%{customdata[0]}</b> · zona %{customdata[3]}<br>%{customdata[1]}<br>"
                 "$%{customdata[2]:,.0f} por noche · %{customdata[4]}<extra></extra>")
    seleccion = (seleccion or [])[:3]
    grupos = [(D.etiqueta_grupo(agrupar, v), c["series"][i], datos[datos[agrupar] == v], v) for i, v in enumerate(seleccion)]
    # Con una selección solo se ven sus anuncios: el resto de la ciudad desaparece para enfocar la zona
    visibles = pd.concat([g for _, _, g, _ in grupos]) if grupos else datos
    tam = 8 if grupos else 6

    # 1) Contorno de cada zona elegida, debajo de los puntos: halo del color de fondo + borde del color de la serie
    lat_borde, lon_borde = [], []
    for nombre, color, g, valor in grupos:
        lat, lon = D.contorno(agrupar, valor)
        lat_borde += lat
        lon_borde += lon
        fig.add_trace(go.Scattermap(lat=lat, lon=lon, mode="lines", fill="toself", fillcolor=_rgba(color, 0.08),
                                    line=dict(color=_rgba(c["superficie"], 0.9), width=7), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scattermap(lat=lat, lon=lon, mode="lines", line=dict(color=color, width=2.5),
                                    hoverinfo="skip", showlegend=False))

    # 2) Anuncios
    if colorear == "precio":
        fig.add_trace(go.Scattermap(lat=visibles["latitude"], lon=visibles["longitude"], mode="markers", customdata=_hover(visibles),
                                    hovertemplate=plantilla, name="Precio",
                                    marker=dict(size=tam, opacity=0.85, color=np.log10(visibles["price_num"]), colorscale=c["secuencial"],
                                                cmin=np.log10(80), cmax=np.log10(900),
                                                colorbar=dict(title=dict(text="Precio", font=dict(color=c["texto_sec"])),
                                                              tickvals=np.log10([100, 200, 400, 800]), ticktext=["$100", "$200", "$400", "$800"],
                                                              tickfont=dict(color=c["texto_sec"]), thickness=10, len=0.6, outlinewidth=0))))
    elif colorear == "alerta":
        for alerta in D.ORDEN_ALERTAS:
            g = visibles[visibles["alerta"] == alerta]
            fig.add_trace(go.Scattermap(lat=g["latitude"], lon=g["longitude"], mode="markers", name=f"{D.ICONOS[alerta]} {D.TEXTO_ALERTA[alerta]}",
                                        marker=dict(size=tam, color=c["alertas"][alerta], opacity=0.85),
                                        customdata=_hover(g), hovertemplate=plantilla))
    elif grupos:
        for nombre, color, g, _ in grupos:
            fig.add_trace(go.Scattermap(lat=g["latitude"], lon=g["longitude"], mode="markers", name=nombre,
                                        marker=dict(size=tam, color=color, opacity=0.9), customdata=_hover(g), hovertemplate=plantilla))
    else:
        fig.add_trace(go.Scattermap(lat=datos["latitude"], lon=datos["longitude"], mode="markers", name="Toda la ciudad (elija zonas arriba)",
                                    marker=dict(size=5, color=c["contexto"], opacity=0.7), hoverinfo="skip"))

    # 3) Etiquetas: con selección, el nombre y la mediana sobre el borde norte de cada zona; sin selección, el número de cada zona
    if grupos:
        for nombre, color, g, valor in grupos:
            lat, lon = D.contorno(agrupar, valor)
            norte = int(np.argmax(lat))
            corto = nombre.split(" · ")[0]
            texto = f"{corto} · mediana {usd(g['price_num'].median())}" if len(g) else f"{corto} · sin anuncios con estos filtros"
            # mode="markers+text" con un punto invisible: el modo solo "text" no se dibuja bien en los mapas MapLibre
            fig.add_trace(go.Scattermap(lat=[lat[norte]], lon=[lon[norte]], mode="markers+text", text=[texto], textposition="top center",
                                        marker=dict(size=1, opacity=0), textfont=dict(size=14, color=c["texto"]),
                                        hoverinfo="skip", showlegend=False))
        centro, zoom = _encuadre(lat_borde, lon_borde)
    else:
        fig.add_trace(go.Scattermap(lat=D.CENTROS_ZONA["latitude"], lon=D.CENTROS_ZONA["longitude"], mode="markers+text",
                                    text=[str(z) for z in D.CENTROS_ZONA.index], textfont=dict(size=13, color="#ffffff"),
                                    marker=dict(size=24, color=c["primario"], opacity=0.9), hoverinfo="skip", showlegend=False))
        centro, zoom = dict(lat=34.05, lon=-118.30), 8.6
    fig.update_layout(map=dict(style=c["mapa"], center=centro, zoom=zoom), uirevision=f"{agrupar}-{seleccion}")
    base(fig, tema, 520, leyenda=colorear != "precio")
    fig.update_layout(margin=dict(l=0, r=0, t=30 if colorear != "precio" else 0, b=0))
    if grupos:
        con_datos = [(n, g) for n, _, g, _ in grupos if len(g)]
        if not con_datos:
            titulo = "La selección no tiene anuncios con estos filtros"
        elif len(grupos) == 1:
            nombre, g = con_datos[0]
            dif = (g["price_num"].median() / datos["price_num"].median() - 1) * 100
            n = f"{len(g):,}".replace(",", ".")
            titulo = (f"{nombre}: {n} anuncios con mediana de {usd(g['price_num'].median())} por noche, "
                      f"{pct(abs(dif))} {'más' if dif >= 0 else 'menos'} que la ciudad")
        else:
            caro = max(con_datos, key=lambda x: x[1]["price_num"].median())
            titulo = f"{caro[0]} es la más cara de la selección: mediana de {usd(caro[1]['price_num'].median())} por noche"
    else:
        por_zona = datos.groupby("zona")["price_num"].agg(["median", "size"])
        grandes = por_zona[por_zona["size"] >= 100].sort_values("median", ascending=False)
        if len(grandes) >= 2:
            titulo = (f"{len(datos):,} anuncios: los precios más altos están en {D.NOMBRE_ZONA[grandes.index[0]]} ({usd(grandes['median'].iloc[0])}) "
                      f"y {D.NOMBRE_ZONA[grandes.index[1]]} ({usd(grandes['median'].iloc[1])})").replace(",", ".", 1)
        else:
            titulo = f"{len(datos):,} anuncios con estos filtros".replace(",", ".")
    return fig, titulo


@callback(Output("m-hist", "figure"), Output("m-hist-t", "children"), *FILTROS)
def histograma(agrupar, seleccion, segmentos, hab_min, hab_max, pmin, pmax, tema):
    datos = _filtrados(segmentos, hab_min, hab_max, pmin, pmax)
    c = t(tema)
    if not len(datos):
        return vacia(tema), "Sin datos"
    bins = np.logspace(np.log10(40), np.log10(1800), 36)
    centros = np.sqrt(bins[:-1] * bins[1:])
    fig = go.Figure()

    def barras(g, nombre, color, opacidad):
        conteo, _ = np.histogram(g["price_num"], bins=bins)
        fig.add_trace(go.Bar(x=centros, y=conteo / max(len(g), 1) * 100, width=np.diff(bins) * 0.9, name=nombre, marker_color=color,
                             opacity=opacidad, marker_cornerradius=2,
                             hovertemplate=f"{nombre}<br>" + "~$%{x:,.0f}: %{y:.1f} % de los anuncios<extra></extra>"))

    grupos = D.por_grupo(datos, agrupar, seleccion, c["series"]) if seleccion else []
    barras(datos, "Toda la ciudad", c["contexto"] if grupos else c["primario"], 1 if grupos else 0.9)
    for nombre, color, g in grupos:
        if len(g):
            barras(g, nombre, color, 0.8)
    med = datos["price_num"].median()
    fig.add_vline(x=med, line=dict(color=c["texto_ter"], dash="dot", width=1))
    fig.add_annotation(x=np.log10(med), y=0.98, yref="paper", text=f"mediana {usd(med)}", showarrow=False, xanchor="left", xshift=4,
                       font=dict(size=11, color=c["texto_sec"]))
    ejes_precio(fig.layout.xaxis)
    fig.update_yaxes(title="% de anuncios", rangemode="tozero")
    fig.update_layout(barmode="overlay")
    base(fig, tema, 340, leyenda=bool(grupos))
    p25, p75 = datos["price_num"].quantile([0.25, 0.75])
    con_datos = [(n, g) for n, _, g in grupos if len(g)]
    if not grupos:
        titulo = f"La mitad de los anuncios cobra entre {usd(p25)} y {usd(p75)} por noche"
    elif con_datos:
        titulo = "Precio mediano por noche · " + " · ".join(f"{n.split(' · ')[0]}: {usd(g['price_num'].median())}" for n, g in con_datos)
    else:
        titulo = "La selección no tiene anuncios con estos filtros"
    return fig, titulo


@callback(Output("m-rango", "figure"), Output("m-rango-t", "children"), *FILTROS)
def rango_por_tipo(agrupar, seleccion, segmentos, hab_min, hab_max, pmin, pmax, tema):
    datos = _filtrados(segmentos, hab_min, hab_max, pmin, pmax)
    c = t(tema)
    if not len(datos):
        return vacia(tema), "Sin datos"
    orden = datos.groupby("segmento_es")["price_num"].median().sort_values().index.tolist()
    grupos = D.por_grupo(datos, agrupar, seleccion, c["series"])
    fig = go.Figure()
    n = len(grupos)
    for k, (nombre, color, g) in enumerate(grupos):
        q = g.groupby("segmento_es")["price_num"].quantile([0.1, 0.25, 0.5, 0.75, 0.9]).unstack().reindex(orden)
        conteo = g.groupby("segmento_es").size().reindex(orden)
        y = np.arange(len(orden)) + (k - (n - 1) / 2) * 0.22
        for i, seg in enumerate(orden):
            if seg not in q.index or np.isnan(q.loc[seg, 0.5]) or conteo.get(seg, 0) < 5:
                continue
            fila = q.loc[seg]
            fig.add_trace(go.Scatter(x=[fila[0.1], fila[0.9]], y=[y[i]] * 2, mode="lines", line=dict(color=color, width=1.5),
                                     opacity=0.55, hoverinfo="skip", showlegend=False))
            fig.add_trace(go.Scatter(x=[fila[0.25], fila[0.75]], y=[y[i]] * 2, mode="lines", line=dict(color=color, width=10),
                                     opacity=0.55, hoverinfo="skip", showlegend=False))
            fig.add_trace(go.Scatter(x=[fila[0.5]], y=[y[i]], mode="markers", name=nombre, legendgroup=nombre, showlegend=(i == 0 and n > 1),
                                     marker=dict(size=11, color=color, line=dict(color=c["superficie"], width=2)),
                                     hovertemplate=(f"<b>{seg}</b> · {nombre}<br>Mediana {usd(fila[0.5])}<br>"
                                                    f"La mitad cobra entre {usd(fila[0.25])} y {usd(fila[0.75])}<br>"
                                                    f"{int(conteo[seg])} anuncios<extra></extra>")))
    ejes_precio(fig.layout.xaxis)
    fig.update_yaxes(tickvals=list(range(len(orden))), ticktext=orden, range=[-0.6, len(orden) - 0.4])
    base(fig, tema, 360, leyenda=n > 1)
    medianas = datos.groupby("segmento_es")["price_num"].median()
    if len(medianas) < 2:
        return fig, f"{medianas.index[0]}: la mitad de los anuncios cobra entre {usd(datos['price_num'].quantile(0.25))} y {usd(datos['price_num'].quantile(0.75))}"
    return fig, (f"Una {medianas.idxmax().lower()} cobra {dec(medianas.max() / medianas.min(), 1)} veces lo que una "
                 f"{medianas.idxmin().lower()} ({usd(medianas.max())} contra {usd(medianas.min())} de mediana)")


def _por_relativo(agrupar, seleccion, segmentos, hab_min, hab_max, pmin, pmax, tema, columna):
    datos = _filtrados(segmentos, hab_min, hab_max, pmin, pmax)
    c = t(tema)
    fig = go.Figure()
    grupos = D.por_grupo(datos, agrupar, seleccion, c["series"])
    resumen = None
    for nombre, color, g in grupos:
        tabla = g.groupby("tramo_relativo", observed=False)[columna].agg(["median", "size"])
        tabla = tabla[tabla["size"] >= 5]
        resumen = tabla if resumen is None else resumen
        mejor = tabla["median"].idxmax() if len(tabla) else None
        colores = [color if (len(grupos) > 1 or k == mejor) else c["contexto"] for k in tabla.index]
        texto = [usd(v) if columna == "ingreso_anual" else f"{v:.0f}" for v in tabla["median"]]
        fig.add_trace(go.Bar(x=tabla.index.astype(str), y=tabla["median"], name=nombre, marker_color=colores, customdata=tabla["size"],
                             text=texto, textposition="outside", cliponaxis=False, textfont=dict(color=c["texto_sec"]),
                             hovertemplate=f"{nombre}<br>" + "Cobra %{x} de su grupo: %{text} · %{customdata} anuncios<extra></extra>"))
    fig.update_xaxes(title="Precio frente a anuncios parecidos (100 % = la mediana de su grupo)")
    fig.update_yaxes(visible=False, rangemode="tozero")
    fig.update_layout(barmode="group")
    base(fig, tema, 330, leyenda=len(grupos) > 1)
    return fig, resumen


@callback(Output("m-relativo-ocup", "figure"), Output("m-relativo-ocup-t", "children"), *FILTROS)
def relativo_ocupacion(*args):
    fig, r = _por_relativo(*args, "ocupacion")
    if r is None or r.empty:
        return fig, "Sin datos suficientes"
    return fig, (f"Cobrar por debajo de los parecidos llena más el calendario: {r['median'].iloc[0]:.0f} noches al año con menos del 70 % "
                 f"contra {r['median'].iloc[-1]:.0f} con más del 130 %")


@callback(Output("m-relativo-ing", "figure"), Output("m-relativo-ing-t", "children"), *FILTROS)
def relativo_ingreso(*args):
    fig, r = _por_relativo(*args, "ingreso_anual")
    if r is None or r.empty:
        return fig, "Sin datos suficientes"
    mejor = r["median"].idxmax()
    return fig, (f"Aun así, los que cobran {mejor} de sus parecidos son los que más ingresan al año ({usd(r['median'].max())}): "
                 f"el precio más alto compensa las noches que pierden")


@callback(Output("m-hab-g", "figure"), Output("m-hab-t", "children"), *FILTROS)
def por_habitaciones(agrupar, seleccion, segmentos, hab_min, hab_max, pmin, pmax, tema):
    datos = _filtrados(segmentos, hab_min, hab_max, pmin, pmax)
    c = t(tema)
    if not len(datos):
        return vacia(tema), "Sin datos"
    etiquetas = {0: "Estudio", 1: "1", 2: "2", 3: "3", 4: "4", 5: "5+"}
    fig = go.Figure()
    for nombre, color, g in D.por_grupo(datos, agrupar, seleccion, c["series"]):
        tabla = g.groupby("hab_tramo")["price_num"].agg(["median", "size"])
        tabla = tabla[tabla["size"] >= 5]
        fig.add_trace(go.Bar(x=[etiquetas[i] for i in tabla.index], y=tabla["median"], name=nombre, marker_color=color, customdata=tabla["size"],
                             text=[usd(v) for v in tabla["median"]], textposition="outside", cliponaxis=False, textfont=dict(color=c["texto_sec"]),
                             hovertemplate=f"{nombre}<br>" + "%{x} habitaciones: mediana $%{y:,.0f} · %{customdata} anuncios<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(visible=False, rangemode="tozero")
    fig.update_xaxes(title="Habitaciones")
    base(fig, tema, 330, leyenda=bool(seleccion))
    tabla = datos.groupby("hab_tramo")["price_num"].median()
    salto = tabla.diff().iloc[1:].mean() if len(tabla) > 1 else 0
    return fig, f"Cada habitación adicional suma en promedio {usd(salto)} a la mediana por noche"


def _serie(tabla, agrupar, v, columna):
    nivel = "zona" if agrupar == "zona" else "vecindario"
    return tabla[(tabla["nivel"] == nivel) & (tabla["grupo"] == str(v))].set_index("mes")[columna]


@callback(Output("m-temporada", "figure"), Output("m-temporada-t", "children"), Input("m-agrupar", "value"), Input("m-sel", "value"), TEMA)
def temporada(agrupar, seleccion, tema):
    c = t(tema)
    fig = go.Figure()
    meses = pd.period_range("2023-09", "2026-08", freq="M").astype(str)
    series = [("Toda la ciudad", None, D.resenas_mes[D.resenas_mes["nivel"] == "ciudad"].set_index("mes")["resenas"])]
    for i, v in enumerate((seleccion or [])[:3]):
        series.append((D.etiqueta_grupo(agrupar, v), c["series"][i], _serie(D.resenas_mes, agrupar, v, "resenas")))
    perfil_ciudad = None
    for nombre, color, s in series:
        s = s.reindex(meses, fill_value=0)
        perfil = s.groupby(s.index.str[5:7].astype(int)).sum()
        perfil = perfil / perfil.sum() * 100
        if perfil_ciudad is None:
            perfil_ciudad = perfil
            pico = perfil.idxmax()
            colores = [c["primario"] if m == pico else c["contexto"] for m in perfil.index] if len(series) == 1 else c["contexto"]
        else:
            colores = color
        fig.add_trace(go.Bar(x=[D.MESES_ES[m].capitalize() for m in perfil.index], y=perfil.values, name=nombre, marker_color=colores,
                             hovertemplate=f"{nombre}<br>" + "%{x}: %{y:.1f} % de las reseñas del año<extra></extra>"))
    fig.add_hline(y=100 / 12, line=dict(color=c["texto_ter"], dash="dot", width=1))
    fig.add_annotation(x=1, xref="paper", y=100 / 12, text="mes promedio", showarrow=False, xanchor="right", yshift=8,
                       font=dict(color=c["texto_ter"], size=11))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="% de las reseñas del año", rangemode="tozero", ticksuffix=" %")
    base(fig, tema, 330, leyenda=len(series) > 1)
    alto, bajo = perfil_ciudad.idxmax(), perfil_ciudad.idxmin()
    return fig, (f"{D.MESES_LARGO[alto].capitalize()} es el mes con más demanda ({perfil_ciudad.max() / perfil_ciudad.min():.1f} veces "
                 f"{D.MESES_LARGO[bajo]})").replace(".", ",")


@callback(Output("m-disp", "figure"), Output("m-disp-t", "children"), Input("m-agrupar", "value"), Input("m-sel", "value"), TEMA)
def disponibilidad(agrupar, seleccion, tema):
    c = t(tema)
    fig = go.Figure()
    meses = [m for m in sorted(D.disponibilidad_mes["mes"].unique()) if "2026-10" <= m <= "2027-08"]
    series = [("Toda la ciudad", c["texto_ter"] if seleccion else c["primario"],
               D.disponibilidad_mes[D.disponibilidad_mes["nivel"] == "ciudad"].set_index("mes")["pct_no_disponible"])]
    for i, v in enumerate((seleccion or [])[:3]):
        series.append((D.etiqueta_grupo(agrupar, v), c["series"][i], _serie(D.disponibilidad_mes, agrupar, v, "pct_no_disponible")))
    ciudad = None
    for nombre, color, s in series:
        s = s.reindex(meses)
        ciudad = s if ciudad is None else ciudad
        fig.add_trace(go.Scatter(x=pd.to_datetime(s.index), y=s.values, mode="lines+markers", name=nombre, line=dict(color=color, width=2.5, shape="spline"),
                                 marker=dict(size=6), hovertemplate=f"{nombre}<br>" + "%{x|%m/%Y}: %{y:.0f} % no disponible<extra></extra>"))
    if not seleccion:
        fig.add_trace(go.Scatter(x=pd.to_datetime(ciudad.index), y=ciudad.values, fill="tozeroy", mode="none",
                                 fillcolor="rgba(224,85,143,0.12)", hoverinfo="skip", showlegend=False))
    fig.update_yaxes(title="% de noches no disponibles", rangemode="tozero", ticksuffix=" %")
    fig.update_xaxes(tickvals=pd.to_datetime(meses), ticktext=[f"{D.MESES_ES[int(m[5:])]} {m[2:4]}" for m in meses])
    base(fig, tema, 300, leyenda=bool(seleccion))
    bajo, alto = ciudad.idxmin(), ciudad.idxmax()
    return fig, (f"El calendario está más libre en {D.MESES_LARGO[int(bajo[5:])]} ({ciudad.min():.0f} % no disponible) y se llena "
                 f"primero en {D.MESES_LARGO[int(alto[5:])]} ({ciudad.max():.0f} %)")
