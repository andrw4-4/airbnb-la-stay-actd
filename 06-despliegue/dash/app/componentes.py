"""Piezas de interfaz reutilizadas en varias pestañas."""
from dash import dcc, html


def tarjeta(*hijos, clase=""):
    return html.Div(list(hijos), className=f"tarjeta {clase}")


def titulo_grafica(id_titulo, subtitulo=None, titulo=""):
    """Título que cuenta el hallazgo (se actualiza con los datos) + subtítulo que explica qué se ve."""
    hijos = [html.H3(titulo, id=id_titulo, className="titulo-hallazgo")]
    if subtitulo:
        hijos.append(html.P(subtitulo, className="subtitulo"))
    return html.Div(hijos)


def grafica(id_grafica, id_titulo, subtitulo, clase=""):
    return tarjeta(titulo_grafica(id_titulo, subtitulo), dcc.Graph(id=id_grafica, config={"displayModeBar": False}), clase=clase)


def kpi(titulo, valor, detalle="", clase=""):
    return html.Div([html.Div(titulo, className="kpi-titulo"), html.Div(valor, className=f"kpi-valor {clase}"),
                     html.Div(detalle, className="kpi-detalle")], className="kpi")


def campo(etiqueta, componente, clase=""):
    return html.Div([html.Label(etiqueta, className="etiqueta"), componente], className=f"campo {clase}")
