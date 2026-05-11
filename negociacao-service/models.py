import uuid
from sqlalchemy import Column, Numeric, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from database import Base


class ProcessoNegociacao(Base):
    """
    Gerencia negociações diretas (modo = 'direto': oferta == demanda).
    Tabela oficial: processo_negociacao.
    """

    __tablename__ = "processo_negociacao"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    produto_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    modo = Column(String(20), nullable=False, default="direto")
    status = Column(String(20), nullable=False, default="ABERTO")
    total_demanda = Column(Numeric(18, 4), nullable=False)
    total_oferta = Column(Numeric(18, 4), nullable=False)
    data_inicio = Column(DateTime(timezone=True), server_default=func.now())
    data_fim = Column(DateTime(timezone=True), nullable=True)
    valor_acordado = Column(Numeric(18, 4), nullable=True)
