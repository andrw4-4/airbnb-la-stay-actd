from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

APTO = {"vecindario": "Hollywood", "tipo_propiedad": "Entire rental unit", "huespedes": 4, "habitaciones": 1,
        "banos": 1, "noches_minimas": 2, "servicios": ["am_kitchen", "am_workspace", "am_air_conditioning"]}


def test_health():
    datos = client.get("/api/v1/health").json()
    assert datos["name"] == "LA LA Stay API"
    assert "red_precio.keras" in datos["modelos"]


def test_opciones():
    datos = client.get("/api/v1/opciones").json()
    assert "Hollywood" in datos["vecindarios"] and len(datos["servicios"]) == 27


def test_precio_dos_modelos():
    datos = client.post("/api/v1/precio", json={"apto": APTO}).json()
    assert 20 < datos["precio_red"] < 2000 and 20 < datos["precio_ridge"] < 2000
    assert datos["precio_recomendado"] == datos["precio_red"]


def test_alerta_tec_original():
    datos = client.post("/api/v1/alerta-tec", json={"apto": APTO, "precio": 5000}).json()
    assert datos["alerta"] == "Too High" and datos["fuente_referencia"] in ("grupo exacto", "todo el vecindario", "toda la ciudad")


def test_alerta_sigue_la_regla():
    datos = client.post("/api/v1/alerta", json={"apto": APTO, "precio": 10_000 / 3}).json()
    assert datos["alerta"] == "Too High" and datos["ratio"] > 1.10
    datos = client.post("/api/v1/alerta", json={"apto": APTO, "precio": 25}).json()
    assert datos["alerta"] == "Opportunity to Charge More"


def test_top_y_camino():
    datos = client.post("/api/v1/top", json={"apto": APTO}).json()
    assert 0 <= datos["probabilidad_top"] <= 1 and 0 <= datos["noches_esperadas"] <= 365
    camino = client.post("/api/v1/camino-top", json={"apto": APTO}).json()
    probs = [camino["inicio"]["probabilidad_top"]] + [p["probabilidad_top"] for p in camino["pasos"]]
    assert probs == sorted(probs)


def test_evaluar_y_errores():
    datos = client.post("/api/v1/evaluar", json={"apto": APTO, "precio": 150}).json()
    assert datos["alerta"]["precio"] == 150 and datos["alerta_tec"]["precio"] == 150 and "camino" in datos
    assert client.post("/api/v1/precio", json={"apto": {**APTO, "vecindario": "Narnia"}}).status_code == 422
