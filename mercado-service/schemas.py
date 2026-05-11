from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class EstadoMercadoResponse(BaseModel):
    id: UUID
    produto_id: UUID
    total_demanda: Decimal
    total_oferta: Decimal
    modo_negociacao: Optional[str] = None
    ultima_atualizacao: Optional[datetime] = None

    model_config = {"from_attributes": True}
