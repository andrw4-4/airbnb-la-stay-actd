"""Pestaña 3 · Desempeño de los modelos: cómo les fue a los modelos con anuncios que nunca vieron al entrenar."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html
from plotly.subplots import make_subplots
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, roc_auc_score, roc_curve

import datos as D
from componentes import grafica, kpi, tarjeta
from estilo import anotar_celdas, base, dec, usd
from tema import t

TEMA = Input("tema", "data")
P = D.prueba
MODELOS = {"Modelo Andes (red neuronal)": "pred_red", "Modelo TEC (Ridge)": "pred_ridge"}
TICKS = dict(tickvals=[50, 100, 200, 500, 1000], ticktext=["$50", "$100", "$200", "$500", "$1.000"])


def color_modelo(nombre, tema):
    c = t(tema)
    return c["series"][0] if "Andes" in nombre else c["series"][1]


def metricas(col):
    y, p = P["precio_real"], P[col]
    return {"R²": r2_score(y, p), "MAE": mean_absolute_error(y, p), "RMSE": np.sqrt(mean_squared_error(y, p)), "negativas": int((p < 0).sum())}


MET = {n: metricas(c) for n, c in MODELOS.items()}
MET_TEC_TAL_CUAL = metricas("pred_tec_original")


def fila_modelo(nombre, clase_chip):
    m = MET[nombre]
    return html.Div([
        html.Div([html.Span(className=f"chip {clase_chip}"), html.B(nombre)], className="kpi-grupo"),
        kpi("R² en prueba", dec(m["R²"], 3), "parte de la variación del precio que explica"),
        kpi("Error promedio (MAE)", usd(m["MAE"]), "por noche"),
        kpi("RMSE", usd(m["RMSE"]), "castiga más los errores grandes"),
        kpi("Precios negativos", str(m["negativas"]), f"el Ridge del TEC tal cual tenía {MET_TEC_TAL_CUAL['negativas']}"),
    ], className="kpis fila-kpi fila-kpi-4")


def layout():
    andes, tec = MET["Modelo Andes (red neuronal)"], MET["Modelo TEC (Ridge)"]
    return html.Div([
        html.P(f"Todos los resultados son con los {len(P):,} anuncios de prueba (15 %) que los modelos nunca vieron al entrenar: así "
               "funcionarían con un anuncio nuevo.".replace("1,100", "1.100"), className="intro"),
        html.H2("1 · Precio recomendado", className="seccion"),
        tarjeta(html.H3(f"La red neuronal se equivoca en promedio {usd(andes['MAE'])} por noche, {usd(tec['MAE'] - andes['MAE'])} menos que "
                        f"el Ridge, y explica el {andes['R²'] * 100:.0f} % de la variación del precio", className="titulo-hallazgo"),
                fila_modelo("Modelo Andes (red neuronal)", "chip-1"), fila_modelo("Modelo TEC (Ridge)", "chip-2")),
        html.Div([
            grafica("d-cascada", "d-cascada-t", "R² en prueba. Cada barra agrega un solo cambio al modelo original del TEC. El primer paso "
                    "cambia los datos (el TEC evaluó con precios diarios y mensuales mezclados), así que no es el mismo examen."),
            tarjeta(html.Div([html.Div([html.H3(id="d-real-t", className="titulo-hallazgo"),
                                        html.P("Cada punto es un anuncio de prueba: mientras más cerca de la diagonal, mejor.", className="subtitulo")]),
                              dcc.RadioItems([{"label": "Andes", "value": "Modelo Andes (red neuronal)"},
                                              {"label": "TEC", "value": "Modelo TEC (Ridge)"}, {"label": "Ambos", "value": "ambos"}],
                                             "ambos", id="d-modelo", className="segmentado")], className="cabecera-grafica"),
                    dcc.Graph(id="d-real", config={"displayModeBar": False})),
            grafica("d-rango", "d-rango-t", "Error promedio (MAE) por rango de precio real."),
            grafica("d-errores", "d-errores-t", "Distribución del error porcentual: (predicho − real) / real."),
        ], className="graficas"),
        html.H2("2 · Alerta de precio (¿mi precio está bien?)", className="seccion"),
        html.Div([
            grafica("d-cobertura", "d-cobertura-t", "% de anuncios de prueba que encuentran suficientes parecidos para compararse: regla original "
                    "del TEC (mismo vecindario, tipo, habitaciones y huéspedes, ≥ 5) contra zonas K-means (misma zona, tipo y tamaño, ≥ 10)."),
            grafica("d-alerta-ocup", "d-alerta-ocup-t", "Noches ocupadas al año (mediana) de los anuncios de prueba según la alerta de cada regla. "
                    "Si la alerta sirve, los de precio alto deberían ocuparse menos."),
        ], className="graficas"),
        html.H2("3 · ¿Será TOP? (nota ≥ 4,95)", className="seccion"),
        html.Div([
            grafica("d-roc", "d-roc-t", "Curva ROC en prueba: mientras más arriba de la diagonal (azar), mejor separa los TOP de los no TOP."),
            grafica("d-confusion", "d-confusion-t", "Matriz de confusión de la red neuronal en prueba (umbral 50 %)."),
        ], className="graficas"),
    ])


@callback(Output("d-cascada", "figure"), Output("d-cascada-t", "children"), TEMA)
def cascada(tema):
    c = t(tema)
    r2 = D.camino_r2["R²"].tolist()
    pasos = ["TEC original<br>(su base)", "Datos diarios<br>y activos", "log(precio)", "Red neuronal", "Modelo Andes"]
    fig = go.Figure(go.Waterfall(
        x=pasos, measure=["absolute", "relative", "relative", "relative", "total"],
        y=[r2[0], r2[1] - r2[0], r2[2] - r2[1], r2[3] - r2[2], 0],
        text=[dec(r2[0], 3), f"+{dec(r2[1] - r2[0], 3)}", dec(r2[2] - r2[1], 3), f"+{dec(r2[3] - r2[2], 3)}", dec(r2[3], 3)],
        textposition="outside", cliponaxis=False, textfont=dict(color=c["texto_sec"]), connector=dict(line=dict(color=c["linea"])),
        increasing=dict(marker=dict(color=c["secundario"])), decreasing=dict(marker=dict(color=c["contexto"])),
        totals=dict(marker=dict(color=c["primario"])), hovertemplate="%{x}: %{text}<extra></extra>"))
    fig.update_yaxes(range=[0, 0.85], visible=False)
    base(fig, tema, 360)
    return fig, f"El mayor salto viene de los datos (+{dec(r2[1] - r2[0])} de R²); la red neuronal suma +{dec(r2[3] - r2[2], 3)} sobre el Ridge con log"


@callback(Output("d-real", "figure"), Output("d-real-t", "children"), Input("d-modelo", "value"), TEMA)
def real_vs_predicho(eleccion, tema):
    c = t(tema)
    nombres = list(MODELOS) if eleccion == "ambos" else [eleccion]
    fig = make_subplots(1, len(nombres), shared_yaxes=True, horizontal_spacing=0.06,
                        subplot_titles=[f"{n.split(' (')[0]} · R² {dec(MET[n]['R²'], 3)}" for n in nombres])
    for i, n in enumerate(nombres, start=1):
        fig.add_trace(go.Scattergl(x=P["precio_real"], y=P[MODELOS[n]].clip(lower=10), mode="markers",
                                   marker=dict(size=5, color=color_modelo(n, tema), opacity=0.4), name=n,
                                   hovertemplate="Real $%{x:,.0f} · predicho $%{y:,.0f}<extra></extra>"), 1, i)
        fig.add_trace(go.Scatter(x=[30, 2000], y=[30, 2000], mode="lines", line=dict(color=c["texto_ter"], dash="dot", width=1), hoverinfo="skip"), 1, i)
        fig.update_xaxes(type="log", title="Precio real", **TICKS, row=1, col=i)
    fig.update_yaxes(type="log", **TICKS)
    fig.update_yaxes(title="Precio predicho", row=1, col=1)
    fig.update_annotations(font=dict(size=12, color=c["texto_sec"]))
    base(fig, tema, 380)
    fig.update_layout(margin=dict(t=30))
    caros = P["precio_real"] > 500
    sub = {n: (P.loc[caros, MODELOS[n]] - P.loc[caros, "precio_real"]).median() for n in MODELOS}
    return fig, (f"Los dos modelos subestiman los anuncios de más de $500 (error mediano de {usd(abs(sub['Modelo Andes (red neuronal)']))} "
                 f"con la red y {usd(abs(sub['Modelo TEC (Ridge)']))} con el Ridge)")


@callback(Output("d-rango", "figure"), Output("d-rango-t", "children"), TEMA)
def por_rango(tema):
    c = t(tema)
    rangos = pd.cut(P["precio_real"], [0, 100, 250, 500, np.inf], labels=["Hasta $100", "$100–250", "$250–500", "Más de $500"])
    fig = go.Figure()
    maes = {}
    for n, col in MODELOS.items():
        mae = (P[col] - P["precio_real"]).abs().groupby(rangos, observed=False).mean()
        maes[n] = mae
        fig.add_trace(go.Bar(x=mae.index.astype(str), y=mae.values, name=n, marker_color=color_modelo(n, tema),
                             text=[usd(v) for v in mae.values], textposition="outside", cliponaxis=False, textfont=dict(color=c["texto_sec"])))
    conteo = rangos.value_counts().reindex(mae.index)
    fig.update_xaxes(tickvals=list(mae.index.astype(str)), ticktext=[f"{r}<br>({n} anuncios)" for r, n in conteo.items()])
    fig.update_yaxes(visible=False, rangemode="tozero")
    fig.update_layout(barmode="group")
    base(fig, tema, 340, leyenda=True)
    dif = maes["Modelo TEC (Ridge)"] - maes["Modelo Andes (red neuronal)"]
    return fig, f"La ventaja de la red está en los anuncios caros: en los de más de $500 se equivoca {usd(dif.iloc[-1])} menos por noche que el Ridge"


@callback(Output("d-errores", "figure"), Output("d-errores-t", "children"), TEMA)
def errores(tema):
    c = t(tema)
    fig = go.Figure()
    medianas = {}
    for n, col in MODELOS.items():
        e = ((P[col] - P["precio_real"]) / P["precio_real"] * 100).clip(-100, 150)
        medianas[n] = e.abs().median()
        fig.add_trace(go.Histogram(x=e, xbins=dict(start=-100, end=150, size=5), name=n, marker_color=color_modelo(n, tema),
                                   opacity=0.6, histnorm="percent"))
    fig.add_vline(x=0, line=dict(color=c["texto_ter"], dash="dot", width=1))
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title="Error porcentual", ticksuffix=" %")
    fig.update_yaxes(title="% de anuncios", rangemode="tozero")
    base(fig, tema, 340, leyenda=True)
    return fig, (f"La mitad de las predicciones queda a menos de {medianas['Modelo Andes (red neuronal)']:.0f} % del precio real con la red "
                 f"({medianas['Modelo TEC (Ridge)']:.0f} % con el Ridge)")


@callback(Output("d-cobertura", "figure"), Output("d-cobertura-t", "children"), TEMA)
def cobertura(tema):
    c = t(tema)
    valores = {"Regla original del TEC": P["comparables_tec"].mean() * 100, "Regla del TEC con zonas K-means": P["comparables_kmeans"].mean() * 100}
    fig = go.Figure(go.Bar(y=list(valores), x=list(valores.values()), orientation="h", marker_color=[c["contexto"], c["primario"]],
                           text=[f"{v:.0f} %" for v in valores.values()], textposition="outside", cliponaxis=False,
                           textfont=dict(color=c["texto"], size=14), width=0.55))
    fig.update_xaxes(range=[0, 118], visible=False)
    fig.update_yaxes(showline=False)
    base(fig, tema, 230)
    return fig, (f"Con zonas K-means, {valores['Regla del TEC con zonas K-means']:.0f} de cada 100 anuncios se comparan con parecidos de su tipo "
                 f"y tamaño; con la regla original, solo {valores['Regla original del TEC']:.0f}")


@callback(Output("d-alerta-ocup", "figure"), Output("d-alerta-ocup-t", "children"), TEMA)
def alerta_ocupacion(tema):
    c = t(tema)
    reglas = {"Regla original del TEC": "alerta_tec", "Zonas K-means": "alerta_kmeans"}
    cortos = {"Opportunity to Charge More": "▼ Puede<br>cobrar más", "Competitive": "● Compe-<br>titivo", "Too High": "▲ Precio<br>alto"}
    fig = make_subplots(1, 2, shared_yaxes=True, subplot_titles=list(reglas), horizontal_spacing=0.08)
    medianas = {}
    for i, (nombre, col) in enumerate(reglas.items(), start=1):
        m = P.groupby(col)["ocupacion"].median().reindex(D.ORDEN_ALERTAS)
        medianas[nombre] = m
        fig.add_trace(go.Bar(x=[cortos[a] for a in m.index], y=m.values, marker_color=[c["alertas"][a] for a in m.index],
                             text=[f"{v:.0f}" for v in m.values], textposition="outside", cliponaxis=False, textfont=dict(color=c["texto_sec"]),
                             showlegend=False), 1, i)
    fig.update_yaxes(visible=False, rangemode="tozero")
    fig.update_annotations(font=dict(size=12, color=c["texto_sec"]))
    base(fig, tema, 330)
    fig.update_layout(margin=dict(t=30))
    k = medianas["Zonas K-means"]
    return fig, (f"Con zonas K-means, los anuncios con precio alto se ocupan {k['Competitive'] - k['Too High']:.0f} noches menos al año que los "
                 f"competitivos; 'puede cobrar más' no se ocupa menos")


@callback(Output("d-roc", "figure"), Output("d-roc-t", "children"), TEMA)
def roc(tema):
    c = t(tema)
    fig = go.Figure()
    aucs = {}
    for nombre, col, color in [("Red neuronal", "prob_red", c["series"][0]), ("Regresión logística", "prob_logistica", c["series"][2])]:
        fpr, tpr, _ = roc_curve(D.prueba_top["top_real"], D.prueba_top[col])
        aucs[nombre] = roc_auc_score(D.prueba_top["top_real"], D.prueba_top[col])
        fig.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines", name=f"{nombre} · AUC {dec(aucs[nombre], 3)}", line=dict(color=color, width=2.5)))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=c["texto_ter"], dash="dot", width=1), name="Azar", hoverinfo="skip"))
    fig.update_xaxes(title="Falsos positivos (no TOP clasificados como TOP)", range=[0, 1])
    fig.update_yaxes(title="Verdaderos positivos (TOP detectados)", range=[0, 1.02])
    base(fig, tema, 360, leyenda=True)
    return fig, (f"La red y la regresión logística empatan (AUC {dec(aucs['Red neuronal'])} contra {dec(aucs['Regresión logística'])}): "
                 f"las características del anuncio solo explican parte de la nota")


@callback(Output("d-confusion", "figure"), Output("d-confusion-t", "children"), TEMA)
def confusion(tema):
    c = t(tema)
    y = D.prueba_top["top_real"]
    pred = (D.prueba_top["prob_red"] >= 0.5).astype(int)
    m = pd.crosstab(y, pred).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
    porc = (m.div(m.sum(axis=1), axis=0) * 100).values
    texto = [[f"<b>{m.iloc[i, j]}</b><br>{porc[i, j]:.0f} %" for j in range(2)] for i in range(2)]
    x, yy = ["Predicho: no TOP", "Predicho: TOP"], ["Real: no TOP", "Real: TOP"]
    fig = go.Figure(go.Heatmap(z=porc, x=x, y=yy, colorscale=c["secuencial"], showscale=False, xgap=4, ygap=4, hoverinfo="skip", zmin=0, zmax=100))
    anotar_celdas(fig, porc, x, yy, texto, c["secuencial"], 0, 100)
    fig.update_yaxes(autorange="reversed", showline=False)
    fig.update_xaxes(side="top", showline=False)
    base(fig, tema, 300)
    acierto = (pred == y).mean() * 100
    return fig, f"La red detecta {porc[1, 1]:.0f} % de los TOP y acierta en {acierto:.0f} de cada 100 anuncios: sirve como orientación, no como garantía"
