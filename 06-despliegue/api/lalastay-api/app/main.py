from typing import Any

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from loguru import logger

from app.api import api_router
from app.config import settings

app = FastAPI(title=settings.PROJECT_NAME, openapi_url=f"{settings.API_V1_STR}/openapi.json")

root_router = APIRouter()


@root_router.get("/")
def index() -> Any:
    """Página de inicio de la API."""
    body = (
        "<html><body style='padding: 10px;'>"
        f"<h1>{settings.PROJECT_NAME}</h1>"
        "<div>Documentación: <a href='/docs'>/docs</a></div>"
        "</body></html>"
    )
    return HTMLResponse(content=body)


app.include_router(api_router, prefix=settings.API_V1_STR)
app.include_router(root_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    # Solo para desarrollo local; en el contenedor se usa run.sh
    logger.warning("Modo desarrollo")
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="debug")
