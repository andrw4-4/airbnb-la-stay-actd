from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Apto(BaseModel):
    """Características del apartamento que ingresa el anfitrión."""

    vecindario: str = Field(..., description="Vecindario (neighbourhood_model)")
    tipo_propiedad: str = Field(..., description="Tipo de propiedad (property_type_model)")
    huespedes: int = Field(..., ge=1, le=16)
    habitaciones: float = Field(..., ge=0, le=12)
    banos: float = Field(1.0, ge=0, le=12)
    bano_compartido: bool = False
    noches_minimas: int = Field(2, ge=1, le=27, description="Noches mínimas (el modelo es para estadías de menos de 28 noches)")
    servicios: list[str] = Field(default_factory=list, description="Columnas am_* de los servicios que tiene")
    total_servicios: Optional[int] = Field(None, ge=0, le=150, description="Total de servicios listados en Airbnb")
    latitud: Optional[float] = Field(None, ge=33.3, le=34.9)
    longitud: Optional[float] = Field(None, ge=-119.0, le=-117.6)

    @field_validator("vecindario")
    @classmethod
    def vecindario_valido(cls, v):
        from app.modelos import modelos

        if v not in modelos().info["vecindarios"]:
            raise ValueError("vecindario no reconocido; consulte /api/v1/opciones")
        return v

    @field_validator("tipo_propiedad")
    @classmethod
    def tipo_valido(cls, v):
        from app.modelos import modelos

        if v not in modelos().info["categorias"]["property_type_model"]:
            raise ValueError("tipo de propiedad no reconocido; consulte /api/v1/opciones")
        return v

    @field_validator("servicios")
    @classmethod
    def servicios_validos(cls, v):
        from app.modelos import modelos

        validos = [c for c in modelos().features if c.startswith("am_")]
        desconocidos = [s for s in v if s not in validos]
        if desconocidos:
            raise ValueError(f"servicios no reconocidos: {desconocidos}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "vecindario": "Hollywood", "tipo_propiedad": "Entire rental unit", "huespedes": 4, "habitaciones": 1,
                "banos": 1, "bano_compartido": False, "noches_minimas": 2,
                "servicios": ["am_kitchen", "am_workspace", "am_air_conditioning", "am_self_check_in"],
            }
        }
    }


class SolicitudPrecio(BaseModel):
    apto: Apto


class SolicitudConPrecio(BaseModel):
    apto: Apto
    precio: Optional[float] = Field(None, gt=0, le=5000, description="Precio por noche; si se omite se usa el precio recomendado")


class RespuestaPrecio(BaseModel):
    precio_recomendado: float
    precio_red: float
    precio_ridge: float
    mae_red: float
    mae_ridge: float


class AlertaTec(BaseModel):
    precio: float
    comparables: int
    referencia: float
    fuente_referencia: str
    ratio: float
    alerta: str


class RespuestaAlerta(BaseModel):
    precio: float
    precio_recomendado: float
    zona: int
    segmento: str
    tramo_habitaciones: str
    comparables: int
    referencia: float
    fuente_referencia: str
    ratio: float
    alerta: str


class RespuestaTop(BaseModel):
    precio: float
    probabilidad_top: float
    es_top: bool
    nota_esperada: float
    noches_esperadas: float


class Paso(BaseModel):
    agregar: str
    columna: str
    probabilidad_top: float
    nota_esperada: float
    noches_esperadas: float


class RespuestaCamino(BaseModel):
    precio: float
    inicio: RespuestaTop
    pasos: list[Paso]
    llega_a_top: bool


class RespuestaEvaluacion(BaseModel):
    """Todo junto: lo que muestra el tablero en una sola llamada."""

    precios: RespuestaPrecio
    precio_recomendado: float
    alerta: RespuestaAlerta
    alerta_tec: AlertaTec
    camino: RespuestaCamino
