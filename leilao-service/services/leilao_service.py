import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from kafka.producer import publicar_evento
from models import Lance, ProcessoNegociacao

logger = logging.getLogger(__name__)

DURACAO_LEILAO_SEGUNDOS = int(os.getenv("DURACAO_LEILAO_SEGUNDOS", "300"))
_MODOS_LEILAO = {"leilao_direto", "leilao_reverso"}


async def criar_leilao(db: Session, payload: dict):
    """Cria um processo de negociação via leilão ao receber modo_negociacao_definido."""
    modo = payload.get("modoNegociacao")
    produto_id = uuid.UUID(str(payload["produtoId"]))

    if modo not in _MODOS_LEILAO:
        logger.info(
            "[LEILAO] Modo '%s' não é leilão | produto=%s | descartando.", modo, produto_id
        )
        return

    ativo = (
        db.query(ProcessoNegociacao)
        .filter(
            ProcessoNegociacao.produto_id == produto_id,
            ProcessoNegociacao.status == "ABERTO",
        )
        .first()
    )
    if ativo:
        logger.info(
            "[LEILAO] Processo já aberto | id=%s | produto=%s | descartando evento duplicado.",
            ativo.id,
            produto_id,
        )
        return

    data_expiracao = datetime.now(timezone.utc) + timedelta(seconds=DURACAO_LEILAO_SEGUNDOS)
    processo = ProcessoNegociacao(
        produto_id=produto_id,
        modo=modo,
        status="ABERTO",
        data_expiracao=data_expiracao,
        total_demanda=Decimal(str(payload.get("totalDemanda", 0))),
        total_oferta=Decimal(str(payload.get("totalOferta", 0))),
    )
    db.add(processo)
    db.commit()
    db.refresh(processo)

    logger.info(
        "[LEILAO] Processo criado | id=%s | produto=%s | modo=%s | "
        "demanda=%.4f | oferta=%.4f | expira=%s | duração=%ds",
        processo.id,
        produto_id,
        modo,
        float(processo.total_demanda),
        float(processo.total_oferta),
        data_expiracao.isoformat(),
        DURACAO_LEILAO_SEGUNDOS,
    )

    await publicar_evento(
        "leilao_iniciado",
        {
            "processoId": str(processo.id),
            "produtoId": str(produto_id),
            "modo": modo,
            "dataExpiracao": data_expiracao.isoformat(),
            "totalDemanda": float(processo.total_demanda),
            "totalOferta": float(processo.total_oferta),
        },
    )


async def registrar_lance(
    db: Session,
    processo_id: uuid.UUID,
    empresa_id: uuid.UUID,
    valor_unitario: Decimal,
    quantidade: Decimal,
) -> Lance:
    processo = (
        db.query(ProcessoNegociacao)
        .filter(ProcessoNegociacao.id == processo_id)
        .first()
    )
    if not processo:
        raise ValueError(f"Processo {processo_id} não encontrado.")
    if processo.status != "ABERTO":
        raise ValueError(f"Processo {processo_id} não está aberto (status={processo.status}).")
    if datetime.now(timezone.utc) > processo.data_expiracao:
        raise ValueError(
            f"Processo {processo_id} expirou em {processo.data_expiracao.isoformat()}."
        )

    lance = Lance(
        processo_id=processo_id,
        empresa_id=empresa_id,
        valor_unitario=valor_unitario,
        quantidade=quantidade,
    )
    db.add(lance)
    db.commit()
    db.refresh(lance)

    logger.info(
        "[LANCE] Registrado | id=%s | processo=%s | empresa=%s | valor=%.4f | qtd=%.4f | modo=%s",
        lance.id,
        processo_id,
        empresa_id,
        float(valor_unitario),
        float(quantidade),
        processo.modo,
    )

    await publicar_evento(
        "lance_realizado",
        {
            "lanceId": str(lance.id),
            "processoId": str(processo_id),
            "produtoId": str(processo.produto_id),
            "empresaId": str(empresa_id),
            "valorUnitario": float(valor_unitario),
            "quantidade": float(quantidade),
            "modo": processo.modo,
        },
    )

    return lance


def ranking_lances(db: Session, processo_id: uuid.UUID, modo: str) -> list[Lance]:
    lances = db.query(Lance).filter(Lance.processo_id == processo_id).all()
    # leilao_direto  → maior valor_unitario vence → decrescente
    # leilao_reverso → menor valor_unitario vence → crescente
    return sorted(lances, key=lambda l: l.valor_unitario, reverse=(modo == "leilao_direto"))
