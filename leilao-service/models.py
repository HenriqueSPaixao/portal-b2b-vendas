import uuid
from sqlalchemy import Column, ForeignKey, Numeric, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database import Base


class ProcessoNegociacao(Base):
    """
    Gerencia leilões (leilao_direto | leilao_reverso).
    Tabela oficial: processo_negociacao.
    """

    __tablename__ = "processo_negociacao"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    produto_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    # leilao_direto | leilao_reverso
    modo = Column(String(20), nullable=False)
    # ABERTO | ENCERRADO
    status = Column(String(20), nullable=False, default="ABERTO")
    data_inicio = Column(DateTime(timezone=True), server_default=func.now())
    data_fim = Column(DateTime(timezone=True), nullable=True)
    valor_reserva = Column(Numeric(18, 4), nullable=True)

    # Campos internos de controle (não existem no banco compartilhado)
    total_demanda = Column(Numeric(18, 4), nullable=True)
    total_oferta = Column(Numeric(18, 4), nullable=True)
    empresa_vencedora_id = Column(UUID(as_uuid=True), nullable=True)
    valor_vencedor = Column(Numeric(18, 4), nullable=True)
    data_expiracao = Column(DateTime(timezone=True), nullable=True)

    lances = relationship("Lance", back_populates="processo", lazy="select")


class Lance(Base):
    """
    Propostas feitas durante processo de negociação.
    Tabela oficial: lance.
    """

    __tablename__ = "lance"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    processo_id = Column(
        UUID(as_uuid=True), ForeignKey("processo_negociacao.id"), nullable=False, index=True
    )
    empresa_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    valor_unitario = Column(Numeric(18, 4), nullable=False)
    quantidade = Column(Numeric(18, 4), nullable=False, default=1)
    data_lance = Column(DateTime(timezone=True), server_default=func.now())

    processo = relationship("ProcessoNegociacao", back_populates="lances")
