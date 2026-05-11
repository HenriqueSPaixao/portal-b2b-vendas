from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, field_validator


class ProcessoNegociacaoResponse(BaseModel):
    id: UUID
    produto_id: UUID
    modo: str
    status: str
    total_demanda: Decimal
    total_oferta: Decimal
    data_inicio: Optional[datetime] = None
    data_fim: Optional[datetime] = None
    valor_acordado: Optional[Decimal] = None

    model_config = {"from_attributes": True}


class FecharNegociacaoRequest(BaseModel):
    valor_acordado: Decimal

    @field_validator("valor_acordado")
    @classmethod
    def valor_positivo(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("O valor acordado deve ser positivo.")
        return v
