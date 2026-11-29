"""Tablero LA LA Stay: análisis de precios de Airbnb en Los Ángeles, desempeño de los modelos y simulador para anfitriones."""
import dash
from dash import Input, Output, State, ctx, dcc, html
from loguru import logger

import api_cliente
from paginas import inicio, mercado, modelos, precio, simulador
from tema import TEMA_INICIAL

FUENTES = ["https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap"]
app = dash.Dash(__name__, title="LA LA Stay · Precios de Airbnb en Los Ángeles", external_stylesheets=FUENTES,
                suppress_callback_exceptions=True)
server = app.server  # lo usa gunicorn (run.sh)

app.layout = html.Div(id="raiz", className=f"tema-{TEMA_INICIAL}", children=[
    dcc.Store(id="tema", data=TEMA_INICIAL),                 # tema activo (lo leen todas las gráficas)
    dcc.Store(id="tema-elegido", storage_type="local"),      # solo guarda lo que el usuario elige con el botón
    html.Div(className="contenedor", children=[
        html.Header(className="encabezado", children=[
            html.Div([html.Span("LA LA Stay", className="marca"), html.Span("Precios de Airbnb en Los Ángeles", className="marca-sub")]),
            html.Div([html.Div(id="estado-api", className="estado"),
                      html.Button(id="boton-tema", n_clicks=0, className="boton-tema", title="Cambiar entre modo claro y oscuro")],
                     className="encabezado-derecha"),
        ]),
        dcc.Tabs(id="pestanas", value="inicio", className="pestanas", children=[
            dcc.Tab(inicio.layout(), label="Inicio", value="inicio", className="pestana", selected_className="pestana-activa"),
            dcc.Tab(mercado.layout(), label="Mercado y precios", value="mercado", className="pestana", selected_className="pestana-activa"),
            dcc.Tab(precio.layout(), label="¿Qué mueve el precio?", value="precio", className="pestana", selected_className="pestana-activa"),
            dcc.Tab(modelos.layout(), label="Desempeño de los modelos", value="modelos", className="pestana", selected_className="pestana-activa"),
            dcc.Tab(simulador.layout(), label="Simulador", value="simulador", className="pestana", selected_className="pestana-activa"),
        ]),
        html.Footer("Equipo LA LA Stay · Reto Global Classroom TEC – Uniandes 2026 · Datos: Inside Airbnb, Los Ángeles, 14 de septiembre de 2026",
                    className="pie"),
    ]),
    dcc.Interval(id="revisar-api", interval=30_000, n_intervals=0),
])


@app.callback(Output("tema-elegido", "data"), Input("boton-tema", "n_clicks"), State("tema", "data"), prevent_initial_call=True)
def cambiar_tema(_, actual):
    return "claro" if actual == "oscuro" else "oscuro"


@app.callback(Output("tema", "data"), Input("tema-elegido", "data"))
def tema_activo(elegido):
    # Sin elección guardada se abre en el tema por defecto (claro)
    return elegido if elegido in ("claro", "oscuro") else TEMA_INICIAL


@app.callback(Output("raiz", "className"), Output("boton-tema", "children"), Input("tema", "data"))
def aplicar_tema(tema):
    return f"tema-{tema}", ("☀  Modo claro" if tema == "oscuro" else "☾  Modo oscuro")


@app.callback(Output("pestanas", "value"), Output("s-modo", "value"),
              Input("ir-nuevo", "n_clicks"), Input("ir-mercado", "n_clicks"), Input("ir-analisis", "n_clicks"), prevent_initial_call=True)
def ir_a(_, __, ___):
    destino = {"ir-nuevo": ("simulador", "nuevo"), "ir-mercado": ("simulador", "mercado"), "ir-analisis": ("mercado", dash.no_update)}
    return destino[ctx.triggered_id]


@app.callback(Output("estado-api", "children"), Output("estado-api", "className"), Input("revisar-api", "n_intervals"))
def estado_api(_):
    conectada, archivos = api_cliente.estado()
    if conectada:
        return f"● Modelos en línea ({archivos} archivos)", "estado ok"
    return f"○ API no disponible en {api_cliente.API_BASE}", "estado error"


if __name__ == "__main__":
    logger.info("Tablero en modo desarrollo")
    app.run(debug=True, host="0.0.0.0", port=8050)
