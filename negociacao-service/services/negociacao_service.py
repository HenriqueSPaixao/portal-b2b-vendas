import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from kafka.producer import publicar_evento
from models import ProcessoNegociacao

logger = logging.getLogger(__name__)


async def processar_modo_negociacao(db: Session, payload: dict):
    """Cria processo de negociação direta quando modoNegociacao == 'direto'."""
    modo = payload.get("modoNegociacao")
    produto_id = uuid.UUID(str(payload["produtoId"]))

    if modo != "direto":
        logger.info(
            "[NEGOCIACAO] Modo '%s' não é direto | produto=%s | ignorando.",
            modo,
            produto_id,
        )
        return

    existente = (
        db.query(ProcessoNegociacao)
        .filter(
            ProcessoNegociacao.produto_id == produto_id,
            ProcessoNegociacao.status == "ABERTO",
        )
        .first()
    )
    if existente:
        logger.info(
            "[NEGOCIACAO] Processo já aberto | id=%s | produto=%s | ignorando evento duplicado.",
            existente.id,
            produto_id,
        )
        return

    processo = ProcessoNegociacao(
        produto_id=produto_id,
        modo="direto",
        status="ABERTO",
        total_demanda=Decimal(str(payload.get("totalDemanda", 0))),
        total_oferta=Decimal(str(payload.get("totalOferta", 0))),
    )
    db.add(processo)
    db.commit()
    db.refresh(processo)

    logger.info(
        "[NEGOCIACAO] Processo criado | id=%s | produto=%s | demanda=%.4f | oferta=%.4f",
        processo.id,
        produto_id,
        float(processo.total_demanda),
        float(processo.total_oferta),
    )


async def fechar_negociacao(
    db: Session, processo_id: uuid.UUID, valor_acordado: Decimal
) -> ProcessoNegociacao:
    """Fecha um processo de negociação direta e publica negociacao_fechada."""
    processo = (
        db.query(ProcessoNegociacao)
        .filter(ProcessoNegociacao.id == processo_id)
        .first()
    )
    if not processo:
        raise ValueError(f"Processo de negociação {processo_id} não encontrado.")
    if processo.status != "ABERTO":
        raise ValueError(
            f"Processo {processo_id} não está aberto (status={processo.status})."
        )

    processo.status = "FECHADO"
    processo.valor_acordado = valor_acordado
    processo.data_fim = datetime.now(timezone.utc)
    db.commit()
    db.refresh(processo)

    logger.info(
        "[NEGOCIACAO] Processo fechado | id=%s | produto=%s | valor=%.4f",
        processo.id,
        processo.produto_id,
        float(valor_acordado),
    )

    await publicar_evento(
        "negociacao_fechada",
        {
            "processoId": str(processo.id),
            "produtoId": str(processo.produto_id),
            "modo": processo.modo,
            "status": processo.status,
            "valorAcordado": float(valor_acordado),
            "origem": "negociacao_direta",
        },
    )

    return processo
