import os

import dash
import requests
from dash import Input, Output, dcc, html
from loguru import logger

# Dirección de la API (se pasa al lanzar el contenedor: -e API_URL=... -e API_PORT=...)
API_URL = os.getenv("API_URL", "localhost")
API_PORT = os.getenv("API_PORT", "8001")
API_BASE = f"http://{API_URL}:{API_PORT}/api/v1"

app = dash.Dash(__name__, title="LA LA Stay", suppress_callback_exceptions=True)
server = app.server  # lo usa gunicorn (run.sh)


def pestaña_pendiente(texto):
    return html.Div(className="tarjeta", children=[html.P(texto)])


app.layout = html.Div(
    className="contenedor",
    children=[
        html.Header(
            className="encabezado",
            children=[
                html.H1("LA LA Stay"),
                html.P("Precio recomendado, alertas de precio y camino a TOP para anfitriones de Airbnb en Los Ángeles"),
                html.Div(id="estado-api", className="estado"),
            ],
        ),
        dcc.Tabs(
            id="pestañas",
            value="nuevo",
            children=[
                dcc.Tab(label="Apto nuevo", value="nuevo"),
                dcc.Tab(label="Apto en el mercado", value="mercado"),
                dcc.Tab(label="Análisis del mercado", value="analisis"),
            ],
        ),
        html.Div(id="contenido"),
        dcc.Interval(id="revisar-api", interval=30_000, n_intervals=0),
    ],
)


@app.callback(Output("contenido", "children"), Input("pestañas", "value"))
def mostrar_pestaña(pestaña):
    # Pendiente (siguiente paso): formularios, llamadas a la API y gráficas
    if pestaña == "nuevo":
        return pestaña_pendiente("Características del apto → precio recomendado, ¿sería TOP? y qué agregar para llegar.")
    if pestaña == "mercado":
        return pestaña_pendiente("Características + precio actual → Opportunity / Competitive / Too High frente a su zona.")
    return pestaña_pendiente("Mapa de zonas K-means, precio por tipo y zona, ocupación según la alerta.")


@app.callback(Output("estado-api", "children"), Input("revisar-api", "n_intervals"))
def estado_api(_):
    try:
        datos = requests.get(f"{API_BASE}/health", timeout=3).json()
        return f"API conectada · versión {datos['api_version']} · {len(datos['modelos'])} archivos de modelos"
    except Exception as error:  # la API no responde
        logger.warning(f"API no disponible en {API_BASE}: {error}")
        return f"API no disponible en {API_BASE}"


if __name__ == "__main__":
    logger.info("Tablero en modo desarrollo")
    app.run(debug=True, host="0.0.0.0", port=8050)
