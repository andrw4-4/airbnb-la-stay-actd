from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuración de la API (cada valor se puede cambiar con una variable de entorno)."""

    PROJECT_NAME: str = "LA LA Stay API"
    API_V1_STR: str = "/api/v1"
    # Carpeta con los modelos serializados que exporta el notebook de 04-modelos
    MODELS_DIR: Path = Path(__file__).resolve().parent.parent / "modelos"
    # Orígenes permitidos para llamar a la API desde el navegador (el tablero llama desde el servidor)
    BACKEND_CORS_ORIGINS: list[str] = ["*"]


settings = Settings()
