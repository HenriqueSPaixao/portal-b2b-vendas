import uuid
from sqlalchemy import Column, ForeignKey, Integer, Numeric, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database import Base


class LeilaoMonitorado(Base):
    """
    Read-model interno: espelho local dos processos de leilão (capturados via leilao_iniciado).
    Não replica no banco compartilhado.
    """

    __tablename__ = "leilao_monitorado"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    processo_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    produto_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    # leilao_direto | leilao_reverso
    modo = Column(String(20), nullable=False)
    data_expiracao = Column(DateTime(timezone=True), nullable=False)
    # monitorando | finalizado | sem_lances
    status = Column(String(20), nullable=False, default="monitorando")
    data_captura = Column(DateTime(timezone=True), server_default=func.now())

    propostas = relationship("LanceProposta", back_populates="leilao", lazy="select")


class LanceProposta(Base):
    """Lance capturado via lance_realizado — tabela interna."""

    __tablename__ = "lance_proposta"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    leilao_monitorado_id = Column(
        UUID(as_uuid=True), ForeignKey("leilao_monitorado.id"), nullable=False, index=True
    )
    lance_id = Column(UUID(as_uuid=True), nullable=False)
    empresa_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    valor_unitario = Column(Numeric(18, 4), nullable=False)
    quantidade = Column(Numeric(18, 4), nullable=False, default=1)
    data_lance = Column(DateTime(timezone=True), server_default=func.now())

    leilao = relationship("LeilaoMonitorado", back_populates="propostas")


class NegociacaoFinalizada(Base):
    """Registro da negociação finalizada — tabela interna do serviço de finalização."""

    __tablename__ = "negociacao_finalizada"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    processo_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    produto_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    modo = Column(String(20), nullable=False)
    # FECHADA | SEM_LANCES
    status = Column(String(20), nullable=False)
    empresa_vencedora_id = Column(UUID(as_uuid=True), nullable=True)
    valor_final = Column(Numeric(18, 4), nullable=True)
    total_candidatos = Column(Integer, nullable=False, default=0)
    data_fechamento = Column(DateTime(timezone=True), server_default=func.now())
