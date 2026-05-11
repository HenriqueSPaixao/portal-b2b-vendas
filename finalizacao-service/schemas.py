from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class LancePropostaResponse(BaseModel):
    id: UUID
    lance_id: UUID
    empresa_id: UUID
    valor_unitario: Decimal
    quantidade: Decimal
    data_lance: Optional[datetime] = None

    model_config = {"from_attributes": True}


class LeilaoMonitoradoResponse(BaseModel):
    id: UUID
    processo_id: UUID
    produto_id: UUID
    modo: str
    status: str
    data_expiracao: Optional[datetime] = None
    data_captura: Optional[datetime] = None

    model_config = {"from_attributes": True}


class LeilaoMonitoradoDetalheResponse(LeilaoMonitoradoResponse):
    propostas: list[LancePropostaResponse] = []


class NegociacaoFinalizadaResponse(BaseModel):
    id: UUID
    processo_id: UUID
    produto_id: UUID
    modo: str
    status: str
    empresa_vencedora_id: Optional[UUID] = None
    valor_final: Optional[Decimal] = None
    total_candidatos: int
    data_fechamento: Optional[datetime] = None

    model_config = {"from_attributes": True}
