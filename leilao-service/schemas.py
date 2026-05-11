from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, field_validator


class LanceCreate(BaseModel):
    empresa_id: UUID
    valor_unitario: Decimal
    quantidade: Decimal = Decimal("1")

    @field_validator("valor_unitario", "quantidade")
    @classmethod
    def positivo(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("O valor deve ser positivo.")
        return v


class LanceResponse(BaseModel):
    id: UUID
    processo_id: UUID
    empresa_id: UUID
    valor_unitario: Decimal
    quantidade: Decimal
    data_lance: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ProcessoNegociacaoResponse(BaseModel):
    id: UUID
    produto_id: UUID
    modo: str
    status: str
    total_demanda: Optional[Decimal] = None
    total_oferta: Optional[Decimal] = None
    data_inicio: Optional[datetime] = None
    data_fim: Optional[datetime] = None
    data_expiracao: Optional[datetime] = None
    empresa_vencedora_id: Optional[UUID] = None
    valor_vencedor: Optional[Decimal] = None

    model_config = {"from_attributes": True}


class ProcessoNegociacaoDetalheResponse(ProcessoNegociacaoResponse):
    lances: list[LanceResponse] = []
