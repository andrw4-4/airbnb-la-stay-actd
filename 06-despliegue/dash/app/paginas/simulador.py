"""Pestaña 4 · Simulador: ¿subo, bajo o mantengo mi precio?, precio recomendado (uno o los dos modelos) y camino a TOP."""
import numpy as np
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dash_table, dcc, html

import api_cliente
import datos as D
from componentes import campo, kpi, tarjeta
from estilo import base, ejes_precio, usd
from tema import t

ENTRADAS = ["vecindario", "tipo", "huespedes", "habitaciones", "banos", "noches", "compartido", "servicios"]


def formulario():
    return html.Div([
        html.H3("Su apartamento", className="titulo-formulario"),
        campo("Vecindario", dcc.Dropdown(D.VECINDARIOS, "Hollywood", id="s-vecindario", clearable=False)),
        campo("Tipo de propiedad", dcc.Dropdown(D.TIPOS, "Entire rental unit", id="s-tipo", clearable=False)),
        html.Div([
            campo("Huéspedes", dcc.Input(id="s-huespedes", type="number", value=4, min=1, max=16, step=1)),
            campo("Habitaciones", dcc.Input(id="s-habitaciones", type="number", value=1, min=0, max=12, step=1)),
            campo("Baños", dcc.Input(id="s-banos", type="number", value=1, min=0, max=12, step=0.5)),
            campo("Noches mín.", dcc.Input(id="s-noches", type="number", value=2, min=1, max=27, step=1)),
        ], className="fila-campos"),
        dcc.Checklist([{"label": "Baño compartido", "value": "si"}], [], id="s-compartido", className="check"),
        html.Div(campo("Precio actual por noche (USD)", dcc.Input(id="s-precio", type="number", value=250, min=10, max=5000, step=1)),
                 id="s-precio-caja"),
        campo("Servicios que tiene", dcc.Checklist([{"label": n, "value": c} for c, n in D.SERVICIOS.items()],
                                                   D.SERVICIOS_INICIALES, id="s-servicios", className="servicios")),
        html.Button("Evaluar", id="s-boton", n_clicks=0, className="boton"),
    ], className="tarjeta formulario")


def layout():
    return html.Div([
        html.Div([
            campo("¿Qué quiere evaluar?", dcc.RadioItems([{"label": "Un apto nuevo", "value": "nuevo"},
                                                          {"label": "Un apto ya publicado", "value": "mercado"}],
                                                         "nuevo", id="s-modo", className="segmentado")),
            campo("Modelo de precio", dcc.RadioItems([{"label": "Andes · red", "value": "red"}, {"label": "TEC · Ridge", "value": "ridge"},
                                                      {"label": "Ambos", "value": "ambos"}], "ambos", id="s-modelo", className="segmentado")),
            html.Div(campo("Regla de la alerta", dcc.RadioItems([{"label": "Zonas K-means", "value": "kmeans"},
                                                                {"label": "Original del TEC", "value": "tec"},
                                                                {"label": "Ambas", "value": "ambas"}], "kmeans", id="s-regla",
                                                               className="segmentado")), id="s-regla-caja"),
        ], className="filtros filtros-3 tarjeta"),
        html.Div([formulario(), dcc.Loading(html.Div(id="s-resultado", className="resultado"), type="dot", color="#e0558f")],
                 className="dos-columnas"),
    ])


@callback(Output("s-precio-caja", "style"), Output("s-regla-caja", "style"), Input("s-modo", "value"))
def mostrar_precio(modo):
    visible = {} if modo == "mercado" else {"display": "none"}
    return visible, visible


def recomendacion(datos, modo, precio_actual, tema):
    """Titular principal: subir, bajar o mantener el precio, con el rango competitivo de anuncios parecidos (zonas K-means)."""
    c = t(tema)
    a = datos["alerta"]
    ref = a["referencia"]
    bajo, alto = ref * 0.9, ref * 1.1
    if modo == "nuevo":
        sugerido = datos["precios"]["precio_red"]
        accion, clase = "Precio sugerido para empezar", "accion-mantener"
        detalle = (f"La red neuronal estima {usd(sugerido)} por noche. Los anuncios parecidos de su zona cobran entre {usd(bajo)} y "
                   f"{usd(alto)} (±10 % de la mediana, {usd(ref)}).")
        if sugerido > alto:
            detalle += " La red ve en su apto características que suben el precio; si aún no tiene reseñas, empezar cerca del rango competitivo le ayuda a conseguir las primeras reservas."
        elif sugerido < bajo:
            detalle += " La red estima menos que sus parecidos: revise qué servicios le faltan frente a ellos."
        principal = usd(sugerido)
    elif a["alerta"] == "Opportunity to Charge More":
        accion, clase, principal = "Suba su precio", "accion-subir", f"{usd(bajo)} – {usd(alto)}"
        detalle = (f"Cobra {usd(precio_actual)}, {abs(a['ratio'] - 1) * 100:.0f} % menos que la mediana de sus parecidos ({usd(ref)}). "
                   f"Puede subir hasta el rango competitivo sin salirse del mercado.")
    elif a["alerta"] == "Too High":
        accion, clase, principal = "Baje su precio", "accion-bajar", f"{usd(bajo)} – {usd(alto)}"
        detalle = (f"Cobra {usd(precio_actual)}, {(a['ratio'] - 1) * 100:.0f} % más que la mediana de sus parecidos ({usd(ref)}). Los "
                   f"anuncios con precio alto se ocupan en promedio menos noches al año.")
    else:
        accion, clase, principal = "Mantenga su precio", "accion-mantener", usd(precio_actual)
        detalle = f"Está dentro del rango competitivo de sus parecidos: entre {usd(bajo)} y {usd(alto)} (mediana {usd(ref)})."
    comp = D.comparables(a["zona"], a["segmento"], a["tramo_habitaciones"])
    fig = go.Figure()
    if len(comp) >= 5:
        bins = np.logspace(np.log10(max(comp["price_num"].min() * 0.9, 30)), np.log10(comp["price_num"].max() * 1.1), 22)
        conteo, bordes = np.histogram(comp["price_num"], bins=bins)
        centros = np.sqrt(bordes[:-1] * bordes[1:])
        fig.add_trace(go.Bar(x=centros, y=conteo, width=np.diff(bordes) * 0.9, marker_color=c["contexto"], name="Anuncios parecidos",
                             hovertemplate="~$%{x:,.0f}: %{y} anuncios<extra></extra>"))
    fig.add_vrect(x0=bajo, x1=alto, fillcolor=c["alertas"]["Competitive"], opacity=0.16, line_width=0)
    fig.add_annotation(x=np.log10(ref), y=1.06, yref="paper", text="rango competitivo", showarrow=False,
                       font=dict(color=c["alertas"]["Competitive"], size=11))
    marcador = precio_actual if modo == "mercado" else datos["precios"]["precio_red"]
    fig.add_vline(x=marcador, line=dict(color=c["primario"], width=3))
    fig.add_annotation(x=np.log10(marcador), y=0.92, yref="paper", text=f"<b>{'su precio' if modo == 'mercado' else 'sugerido'} {usd(marcador)}</b>",
                       showarrow=False, xanchor="left", xshift=6, font=dict(color=c["primario"], size=12))
    ejes_precio(fig.layout.xaxis)
    fig.update_yaxes(title="Anuncios", rangemode="tozero")
    base(fig, tema, 250)
    fig.update_layout(margin=dict(t=26))
    return html.Div([
        html.Div([html.Div(accion, className="accion-titulo-grande"), html.Div(principal, className="accion-valor"),
                  html.P(detalle, className="accion-detalle")], className=f"accion-banner {clase}"),
        html.P(f"Así se ubica frente a los {len(comp)} anuncios parecidos: {D.SEGMENTOS_ES.get(a['segmento'], a['segmento']).lower()}, "
               f"{a['tramo_habitaciones']} habitaciones, zona {a['zona']} ({D.NOMBRE_ZONA[a['zona']].split(' · ')[1]}).", className="subtitulo"),
        dcc.Graph(figure=fig, config={"displayModeBar": False}),
    ], className="tarjeta")


def bloque_precio(datos, modelo, modo, precio_actual, tema):
    c = t(tema)
    p = datos["precios"]
    referencia = datos["alerta"]["referencia"]
    elegidos = []
    if modelo in ("red", "ambos"):
        elegidos.append(("Andes · red neuronal", p["precio_red"], p["mae_red"], c["series"][0]))
    if modelo in ("ridge", "ambos"):
        elegidos.append(("TEC · Ridge", p["precio_ridge"], p["mae_ridge"], c["series"][1]))
    fig = go.Figure()
    for nombre, valor, mae, color in elegidos:
        fig.add_trace(go.Scatter(x=[valor], y=[nombre], mode="markers", marker=dict(size=16, color=color, line=dict(color=c["superficie"], width=2)),
                                 error_x=dict(type="constant", value=mae, color=color, thickness=3, width=0),
                                 hovertemplate=f"{nombre}: ${valor:,.0f} ± ${mae:,.0f}<extra></extra>", showlegend=False))
        fig.add_annotation(x=valor, y=nombre, text=f"<b>{usd(valor)}</b>", showarrow=False, yshift=18, font=dict(color=color, size=13))
    fig.add_vline(x=referencia, line=dict(color=c["texto_ter"], dash="dot", width=1))
    fig.add_annotation(x=referencia, y=1.18, yref="paper", text=f"mediana de parecidos {usd(referencia)}", showarrow=False,
                       font=dict(color=c["texto_ter"], size=11))
    if modo == "mercado":
        fig.add_vline(x=precio_actual, line=dict(color=c["texto"], width=2))
        fig.add_annotation(x=precio_actual, y=-0.32, yref="paper", text=f"su precio {usd(precio_actual)}", showarrow=False,
                           font=dict(color=c["texto"], size=11))
    valores = [v for _, v, _, _ in elegidos] + [referencia] + ([precio_actual] if modo == "mercado" else [])
    margen = max(m for _, _, m, _ in elegidos)
    fig.update_xaxes(range=[max(0, min(valores) - margen * 1.4), max(valores) + margen * 1.4], tickprefix="$", title="Precio por noche")
    fig.update_yaxes(showline=False, autorange="reversed")
    base(fig, tema, 120 + 55 * len(elegidos))
    fig.update_layout(margin=dict(t=30, b=46))
    principal = p["precio_red"] if modelo != "ridge" else p["precio_ridge"]
    if modo == "nuevo":
        titulo = f"Los modelos recomiendan alrededor de {usd(principal)} por noche"
        if modelo == "ambos":
            titulo += f" (difieren en {usd(abs(p['precio_red'] - p['precio_ridge']))})"
    else:
        dif = (precio_actual / principal - 1) * 100
        titulo = (f"Su precio está {abs(dif):.0f} % {'por encima' if dif > 0 else 'por debajo'} de lo que estima el modelo "
                  f"{'Andes' if modelo != 'ridge' else 'TEC'} ({usd(principal)})")
    return tarjeta(html.H3(titulo, className="titulo-hallazgo"),
                   html.P("Punto = estimación del modelo según todas las características del apto; barra = error típico en anuncios de prueba (± MAE).",
                          className="subtitulo"),
                   dcc.Graph(figure=fig, config={"displayModeBar": False}))


def tarjeta_alerta(nombre_regla, a, detalle, tema):
    c = t(tema)
    color = c["alertas"][a["alerta"]]
    dif = (a["ratio"] - 1) * 100
    return html.Div([
        html.Div(nombre_regla, className="kpi-titulo"),
        html.Div([html.Span(D.ICONOS[a["alerta"]], className="icono"), html.Span(D.TEXTO_ALERTA[a["alerta"]])], className="alerta",
                 style={"borderColor": color, "color": color}),
        html.P([html.B(f"{abs(dif):.0f} % {'por encima' if dif >= 0 else 'por debajo'}"), f" de la mediana ({usd(a['referencia'])}) {detalle}"],
               className="detalle-alerta"),
    ], className="kpi alerta-caja")


def bloque_alerta(datos, regla, tema):
    k, tec = datos["alerta"], datos["alerta_tec"]
    cajas = []
    if regla in ("kmeans", "ambas"):
        detalle = (f"de {k['comparables']} anuncios parecidos en la zona {k['zona']}" if k["fuente_referencia"] == "zona y segmento"
                   else "de su tipo y tamaño en toda la ciudad (su zona tiene pocos parecidos)")
        cajas.append(tarjeta_alerta("Regla del TEC con zonas K-means (recomendada)", k, detalle, tema))
    if regla in ("tec", "ambas"):
        detalle = (f"de {tec['comparables']} anuncios con su mismo vecindario, tipo, habitaciones y huéspedes" if tec["fuente_referencia"] == "grupo exacto"
                   else f"de todo su vecindario: solo hay {tec['comparables']} anuncios exactamente iguales al suyo")
        cajas.append(tarjeta_alerta("Regla original del TEC", tec, detalle, tema))
    if regla == "ambas":
        titulo = ("Las dos reglas coinciden" if k["alerta"] == tec["alerta"] else
                  "Las reglas no coinciden: la de zonas K-means compara con anuncios de su mismo tipo y tamaño, por eso la recomendamos")
    else:
        titulo = "Alerta de precio"
    partes = [html.H3(titulo, className="titulo-hallazgo"), html.Div(cajas, className="kpis"),
              html.P("Regla: menos de 0,90 × mediana → puede cobrar más · entre 0,90 y 1,10 → competitivo · más de 1,10 → alto.", className="aviso")]
    # Fuera de este rango quedan los extremos del mercado (2 % abajo, 4,5 % arriba): los modelos casi no tienen casos así
    if k["ratio"] > 2 or k["ratio"] < 0.5:
        lado = "por encima" if k["ratio"] > 2 else "por debajo"
        cuantos = "4,5 %" if k["ratio"] > 2 else "2 %"
        partes.append(html.P(f"Atención: su precio está muy {lado} de lo normal en el mercado. Solo el {cuantos} de los anuncios se aleja "
                             f"tanto de la mediana de sus parecidos, así que los modelos tienen pocos casos como el suyo y sus estimaciones "
                             f"de nota, noches y TOP en este rango son poco confiables.", className="aviso aviso-fuerte"))
    return tarjeta(*partes)


def bloque_top(camino):
    inicio = camino["inicio"]
    precio = camino["precio"]
    titulo = (f"Con un precio de mercado ({usd(precio)}) su apto sería TOP" if inicio["es_top"] else
              f"Al precio de mercado ({usd(precio)}) todavía no sería TOP: {inicio['probabilidad_top']:.0%} de probabilidad")
    hijos = [html.H3(titulo, className="titulo-hallazgo"),
             html.P("TOP = nota ≥ 4,95 con al menos 5 reseñas (38 % de los anuncios). Nota y noches son estimaciones internas de las redes.",
                    className="subtitulo"),
             html.Div([kpi("Probabilidad de ser TOP", f"{inicio['probabilidad_top']:.0%}"),
                       kpi("Nota esperada", f"{inicio['nota_esperada']:.2f}".replace(".", ","), "de 5"),
                       kpi("Noches reservadas al año", f"~{inicio['noches_esperadas']:.0f}", "estimación")], className="kpis")]
    if camino["pasos"]:
        filas = [{"Paso": i + 1, "Agregar": p["agregar"], "Probabilidad TOP": f"{p['probabilidad_top']:.0%}",
                  "Nota esperada": f"{p['nota_esperada']:.2f}".replace(".", ","), "Noches al año": f"~{p['noches_esperadas']:.0f}"}
                 for i, p in enumerate(camino["pasos"])]
        hijos += [html.H4("Camino a TOP: servicios que más lo acercan, uno por uno", className="subtitulo-seccion"),
                  dash_table.DataTable(filas, [{"name": c, "id": c} for c in filas[0]], style_as_list_view=True, cell_selectable=False,
                                       css=[{"selector": "table", "rule": "width: 100%;"}]),
                  html.P("Con estos servicios la red lo clasificaría como TOP." if camino["llega_a_top"] else
                         "Solo con servicios no alcanza: el mayor margen está en la calidad del servicio (limpieza, comunicación, check-in).",
                         className="nota")]
    elif not inicio["es_top"]:
        hijos.append(html.P("Ningún servicio adicional sube su probabilidad: el margen está en la calidad del servicio.", className="nota"))
    hijos.append(html.P("Orientativo: la red acierta en ~2 de cada 3 anuncios (AUC 0,69). Los servicios son asociaciones aprendidas de los "
                        "datos, no garantizan una mejor calificación.", className="aviso"))
    hijos.append(html.P("Por qué se evalúa al precio de mercado y no al suyo: en los datos los anuncios caros están mejor calificados "
                        "(52 % son TOP entre los que cobran más de 1,3 veces la mediana de sus parecidos, contra 24 % entre los que cobran "
                        "menos de 0,7 veces). La red aprendió esa asociación, así que si subiera el precio le devolvería una probabilidad "
                        "mayor. Sería engañoso: los anuncios caros no están mejor calificados por ser caros, sino porque son mejores. "
                        "Ser TOP depende de la calidad del apto y del servicio, no del precio que usted ponga.", className="aviso"))
    return tarjeta(*hijos)


@callback(Output("s-resultado", "children"), Input("s-boton", "n_clicks"), Input("s-modo", "value"), Input("s-modelo", "value"),
          Input("s-regla", "value"), Input("tema", "data"), [State(f"s-{c}", "value") for c in ENTRADAS] + [State("s-precio", "value")])
def evaluar(_, modo, modelo, regla, tema, vecindario, tipo, huespedes, habitaciones, banos, noches, compartido, servicios, precio):
    if None in (huespedes, habitaciones, banos, noches) or (modo == "mercado" and not precio):
        return tarjeta(html.P("Complete los datos del apto (y el precio actual si ya está publicado).", className="error"))
    apto = {"vecindario": vecindario, "tipo_propiedad": tipo, "huespedes": int(huespedes), "habitaciones": float(habitaciones),
            "banos": float(banos), "noches_minimas": int(noches), "bano_compartido": "si" in (compartido or []), "servicios": servicios or []}
    datos, error = api_cliente.evaluar(apto, precio if modo == "mercado" else None)
    if error:
        return tarjeta(html.P(error, className="error"))
    bloques = [recomendacion(datos, modo, precio, tema), bloque_precio(datos, modelo, modo, precio, tema)]
    if modo == "mercado":
        bloques.append(bloque_alerta(datos, regla, tema))
    bloques.append(bloque_top(datos["camino"]))
    return bloques
