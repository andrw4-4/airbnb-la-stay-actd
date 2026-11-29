"""Llamadas del tablero a la API de predicción."""
import os

import requests
from loguru import logger

API_URL = os.getenv("API_URL", "localhost")
API_PORT = os.getenv("API_PORT", "8001")
API_BASE = f"http://{API_URL}:{API_PORT}/api/v1"


def evaluar(apto: dict, precio=None):
    cuerpo = {"apto": apto}
    if precio is not None:
        cuerpo["precio"] = float(precio)
    try:
        r = requests.post(f"{API_BASE}/evaluar", json=cuerpo, timeout=30)
        if r.status_code == 422:
            return None, "Revise los datos: algún valor está fuera de rango."
        r.raise_for_status()
        return r.json(), None
    except requests.RequestException as error:
        logger.error(f"Error llamando a la API: {error}")
        return None, f"No se pudo conectar con la API en {API_BASE}."


def estado():
    try:
        datos = requests.get(f"{API_BASE}/health", timeout=3).json()
        return True, len(datos["modelos"])
    except Exception as error:  # la API no responde
        logger.warning(f"API no disponible en {API_BASE}: {error}")
        return False, 0
