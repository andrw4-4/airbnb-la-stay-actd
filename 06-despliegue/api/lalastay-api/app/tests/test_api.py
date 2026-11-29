from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    respuesta = client.get("/api/v1/health")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["name"] == "LA LA Stay API"
    assert isinstance(datos["modelos"], list)
