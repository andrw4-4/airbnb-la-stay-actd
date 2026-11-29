"""Pestaña 0 · Inicio: la gran idea, tres hallazgos y a dónde ir según lo que necesite el anfitrión."""
import numpy as np
from dash import html
from sklearn.metrics import mean_absolute_error, r2_score

import datos as D
from estilo import usd

A = D.anuncios
_ocup = A.groupby("alerta")["ocupacion"].median()
_dif_ocup = _ocup["Competitive"] - _ocup["Too High"]
_p25, _p75 = A["price_num"].quantile([0.25, 0.75])
_mae_red = mean_absolute_error(D.prueba["precio_real"], D.prueba["pred_red"])
_r2_red, _r2_ridge = r2_score(D.prueba["precio_real"], D.prueba["pred_red"]), r2_score(D.prueba["precio_real"], D.prueba["pred_ridge"])


def hallazgo(numero, texto, detalle):
    return html.Div([html.Div(numero, className="hallazgo-numero"), html.Div(texto, className="hallazgo-texto"),
                     html.Div(detalle, className="hallazgo-detalle")], className="hallazgo")


def dato(valor, texto):
    return html.Div([html.Div(valor, className="hero-dato-valor"), html.Div(texto, className="hero-dato-texto")], className="hero-dato")


def accion(titulo, texto, destino, id_boton):
    return html.Button([html.Div(titulo, className="accion-titulo"), html.Div(texto, className="accion-texto")],
                       id=id_boton, n_clicks=0, className="accion", **{"data-destino": destino})


def layout():
    return html.Div([
        html.Div([
            html.Div("LA LA STAY · LOS ÁNGELES", className="hero-etiqueta"),
            html.H1("¿Cuánto cobrar por su Airbnb en Los Ángeles?", className="hero-titulo"),
            html.P("Le decimos qué precio cobran los anuncios como el suyo, si su precio está bien frente a anuncios parecidos de su "
                   "zona y qué le falta para ser un anuncio TOP.", className="hero-texto"),
            html.Div([dato(f"{len(A):,}".replace(",", "."), "anuncios diarios y activos"), dato("10", "zonas de mercado K-means"),
                      dato(usd(A["price_num"].median()), "precio mediano por noche"), dato("2", "modelos: red neuronal y Ridge")],
                     className="hero-datos"),
            html.P("Para anfitriones con 1 o 2 anuncios · Inside Airbnb, Los Ángeles, septiembre de 2026", className="hero-pie"),
        ], className="hero"),
        html.H2("Lo que encontramos", className="seccion"),
        html.Div([
            hallazgo(f"{_dif_ocup:.0f} noches", "menos al año se ocupan los anuncios con precio alto",
                     f"Los que cobran más de 10 % sobre anuncios parecidos de su zona se ocupan {_ocup['Too High']:.0f} noches al año; "
                     f"los de precio competitivo, {_ocup['Competitive']:.0f}."),
            hallazgo(f"{usd(_p25)}–{usd(_p75)}", "cobra la mitad de los anuncios por noche",
                     "El tipo de alojamiento, los huéspedes, las habitaciones, los baños y la zona son lo que más se relaciona con el precio."),
            hallazgo(f"± {usd(_mae_red)}", "es el error típico del precio que recomendamos",
                     f"La red neuronal explica el {_r2_red * 100:.0f} % de la variación del precio en anuncios que nunca vio "
                     f"(el Ridge del TEC, el {_r2_ridge * 100:.0f} %)."),
        ], className="hallazgos"),
        html.H2("¿Qué quiere hacer?", className="seccion"),
        html.Div([
            accion("Tengo un apto nuevo", "Precio recomendado y qué le falta para ser TOP →", "simulador", "ir-nuevo"),
            accion("Ya tengo un apto publicado", "¿Mi precio está bien frente a anuncios parecidos? →", "simulador", "ir-mercado"),
            accion("Quiero ver el mercado", "Precios por zona, tipo de alojamiento y temporada →", "mercado", "ir-analisis"),
        ], className="acciones"),
    ])
