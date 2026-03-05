from typing import Literal, Optional
from pydantic import BaseModel, Field

Domain = Literal["emae"]
Mode = Literal["template", "free_sql", "conversational"]

Intent = Literal[
    "last_general",
    "ranking_top_bottom",
    "top_by_level",
    "sector_time_series",
    "list_sectors",
    "greeting",
    "help",
    "definition",
    "unknown",
]

class RouteDecision(BaseModel):
    domain: Domain = Field(..., description="Dominio de datos")
    mode: Mode = Field(..., description="template o free_sql")
    intent: Optional[Intent] = Field(None, description="Intent si mode=template")
    sector: Optional[str] = Field(None, description="Nombre del sector si aplica")
    # ✅ nuevo
    year: Optional[int] = Field(None, ge=1900, le=2100, description="Año pedido por el usuario")
    limit: int = Field(10, ge=1, le=200, description="Límite de filas sugerido")
