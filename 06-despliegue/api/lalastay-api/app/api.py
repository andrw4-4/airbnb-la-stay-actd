from fastapi import APIRouter
from loguru import logger

from app import __version__, schemas
from app.config import settings
from app.modelos import modelos

api_router = APIRouter()


@api_router.get("/health", response_model=schemas.Health, status_code=200)
def health() -> dict:
    """Verifica que la API esté en ejecución y lista los modelos disponibles."""
    archivos = sorted(p.name for p in settings.MODELS_DIR.glob("*") if p.is_file() and p.name != "README.md")
    return schemas.Health(name=settings.PROJECT_NAME, api_version=__version__, modelos=archivos).model_dump()


@api_router.get("/opciones")
def opciones() -> dict:
    """Valores válidos y por defecto para armar el formulario del tablero."""
    info = modelos().info
    servicios = [{"columna": c, "nombre": info["nombres_servicio"].get(c, c)} for c in info["base_features"] if c.startswith("am_")]
    return {
        "vecindarios": sorted(info["vecindarios"]),
        "tipos_propiedad": info["categorias"]["property_type_model"],
        "servicios": servicios,
        "servicios_cambiables": info["amenidades_cambiables"],
        "valores_por_defecto": info["valores_por_defecto"],
        "metricas": info["metricas"],
    }


def _alerta(m, frame, precio, recomendado):
    return schemas.RespuestaAlerta(precio=precio, precio_recomendado=recomendado, **m.alerta(frame, precio))


def _top(m, frame, precio, alerta):
    prob, nota, noches = m.evaluar_top(frame, precio, alerta.ratio, alerta.zona)
    return schemas.RespuestaTop(precio=precio, probabilidad_top=float(prob[0]), es_top=bool(prob[0] >= m.info["top"]["umbral"]),
                                nota_esperada=float(nota[0]), noches_esperadas=float(noches[0]))


def _camino(m, frame, precio, alerta):
    # El ratio se recalcula para el precio que se evalúa: la red usa log(precio) y log(ratio) como entradas
    inicio, pasos, llega = m.camino_a_top(frame, precio, precio / alerta.referencia, alerta.zona)
    return schemas.RespuestaCamino(
        precio=precio,
        inicio=schemas.RespuestaTop(precio=precio, es_top=inicio["probabilidad_top"] >= m.info["top"]["umbral"], **inicio),
        pasos=pasos, llega_a_top=llega)


def _precios(m, frame):
    red, ridge = float(m.precio(frame)[0]), float(m.precio_ridge(frame)[0])
    met = m.info["metricas"]
    return schemas.RespuestaPrecio(precio_recomendado=red, precio_red=red, precio_ridge=ridge,
                                   mae_red=met["precio_red"]["MAE ($)"], mae_ridge=met["precio_ridge"]["MAE ($)"])


@api_router.post("/precio", response_model=schemas.RespuestaPrecio)
def precio(solicitud: schemas.SolicitudPrecio):
    """Precio recomendado por noche con los dos modelos: Modelo Andes (red neuronal, el recomendado) y Modelo TEC (Ridge)."""
    m = modelos()
    return _precios(m, m.armar_frame(solicitud.apto))


@api_router.post("/alerta-tec", response_model=schemas.AlertaTec)
def alerta_tec(solicitud: schemas.SolicitudConPrecio):
    """Alerta con la regla original del TEC: mediana del mismo vecindario + tipo + habitaciones + huéspedes (≥ 5 anuncios)."""
    m = modelos()
    frame = m.armar_frame(solicitud.apto)
    precio_usado = solicitud.precio or float(m.precio(frame)[0])
    return schemas.AlertaTec(precio=precio_usado, **m.alerta_tec(frame, precio_usado))


@api_router.post("/alerta", response_model=schemas.RespuestaAlerta)
def alerta(solicitud: schemas.SolicitudConPrecio):
    """Opportunity to Charge More / Competitive / Too High frente a anuncios parecidos de su zona (regla del TEC con zonas K-means)."""
    m = modelos()
    frame = m.armar_frame(solicitud.apto)
    recomendado = float(m.precio(frame)[0])
    return _alerta(m, frame, solicitud.precio or recomendado, recomendado)


@api_router.post("/top", response_model=schemas.RespuestaTop)
def top(solicitud: schemas.SolicitudConPrecio):
    """Probabilidad de ser TOP (nota ≥ 4,95), con la nota y las noches reservadas al año que se esperan."""
    m = modelos()
    frame = m.armar_frame(solicitud.apto)
    recomendado = float(m.precio(frame)[0])
    precio_usado = solicitud.precio or recomendado
    return _top(m, frame, precio_usado, _alerta(m, frame, precio_usado, recomendado))


@api_router.post("/camino-top", response_model=schemas.RespuestaCamino)
def camino_top(solicitud: schemas.SolicitudConPrecio):
    """Servicios que, agregados uno a uno, más acercan el apto a TOP (hasta 4)."""
    m = modelos()
    frame = m.armar_frame(solicitud.apto)
    recomendado = float(m.precio(frame)[0])
    precio_usado = solicitud.precio or recomendado
    return _camino(m, frame, precio_usado, _alerta(m, frame, precio_usado, recomendado))


@api_router.post("/evaluar", response_model=schemas.RespuestaEvaluacion)
def evaluar(solicitud: schemas.SolicitudConPrecio):
    """Todo en una llamada: precio con los dos modelos, alerta con las dos reglas y camino a TOP.

    Sin `precio` (apto nuevo) la alerta se evalúa con el precio recomendado (red); con `precio` (apto en el mercado) se evalúa con su
    precio actual. El camino a TOP siempre se evalúa con el precio recomendado: la red aprendió que los anuncios caros tienden a estar
    mejor calificados, así que evaluarlo con un precio muy por encima del mercado devolvería una probabilidad alta que no es causal."""
    m = modelos()
    frame = m.armar_frame(solicitud.apto)
    precios = _precios(m, frame)
    recomendado = precios.precio_red
    precio_usado = solicitud.precio or recomendado
    al = _alerta(m, frame, precio_usado, recomendado)
    al_tec = schemas.AlertaTec(precio=precio_usado, **m.alerta_tec(frame, precio_usado))
    logger.info(f"Evaluación · {solicitud.apto.tipo_propiedad} en {solicitud.apto.vecindario} · precio {precio_usado:.0f} · "
                f"K-means {al.alerta} · TEC {al_tec.alerta}")
    return schemas.RespuestaEvaluacion(precios=precios, precio_recomendado=recomendado, alerta=al, alerta_tec=al_tec,
                                       camino=_camino(m, frame, recomendado, al))
