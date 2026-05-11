from datetime import datetime, date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, field_validator


class DemandaCreate(BaseModel):
    empresa_comprador_id: UUID
    produto_id: UUID
    quantidade_desejada: Decimal
    endereco_destino_id: Optional[UUID] = None
    is_recorrente: bool = False
    data_proxima_geracao: Optional[date] = None

    @field_validator("quantidade_desejada")
    @classmethod
    def quantidade_positiva(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("quantidade_desejada deve ser maior que zero.")
        return v


class DemandaResponse(BaseModel):
    id: UUID
    empresa_comprador_id: UUID
    produto_id: UUID
    endereco_destino_id: Optional[UUID] = None
    quantidade_desejada: Decimal
    is_recorrente: bool
    data_proxima_geracao: Optional[date] = None
    status: str
    data_cadastro: Optional[datetime] = None

    model_config = {"from_attributes": True}
