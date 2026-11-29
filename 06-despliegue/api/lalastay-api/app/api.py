from fastapi import APIRouter

from app import __version__, schemas
from app.config import settings

api_router = APIRouter()


@api_router.get("/health", response_model=schemas.Health, status_code=200)
def health() -> dict:
    """Verifica que la API esté en ejecución y lista los modelos disponibles."""
    modelos = sorted(p.name for p in settings.MODELS_DIR.glob("*") if p.is_file() and p.name != "README.md")
    return schemas.Health(name=settings.PROJECT_NAME, api_version=__version__, modelos=modelos).model_dump()


# Pendiente (siguiente paso): endpoints que cargan los modelos de MODELS_DIR
#   POST /precio   -> precio recomendado por noche (red neuronal de regresión)
#   POST /alerta   -> Opportunity / Competitive / Too High (regla del TEC con zonas K-means)
#   POST /top      -> probabilidad de ser TOP + nota y reservas esperadas (redes de clasificación y regresión)
#   POST /camino-top -> servicios que acercan el apto a TOP
