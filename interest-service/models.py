import uuid
from sqlalchemy import Column, String, Numeric, Boolean, Date, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from database import Base


class Demanda(Base):
    """Interesse de compra de um comprador — tabela oficial: demanda."""

    __tablename__ = "demanda"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    empresa_comprador_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    produto_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    endereco_destino_id = Column(UUID(as_uuid=True), nullable=True)
    quantidade_desejada = Column(Numeric(18, 4), nullable=False)
    is_recorrente = Column(Boolean, nullable=False, default=False)
    data_proxima_geracao = Column(Date, nullable=True)
    status = Column(String(30), nullable=False, default="ABERTA")
    data_cadastro = Column(DateTime(timezone=True), server_default=func.now())
