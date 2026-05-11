import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from models import LanceProposta, LeilaoMonitorado, NegociacaoFinalizada

logger = logging.getLogger(__name__)


def registrar_leilao(db: Session, payload: dict):
    """Registra um processo de leilão para monitoramento ao receber leilao_iniciado."""
    processo_id = uuid.UUID(str(payload["processoId"]))

    existente = (
        db.query(LeilaoMonitorado)
        .filter(LeilaoMonitorado.processo_id == processo_id)
        .first()
    )
    if existente:
        logger.info(
            "[FINALIZACAO] Leilão já monitorado | processo_id=%s | ignorando.", processo_id
        )
        return

    data_expiracao_raw = payload["dataExpiracao"]
    data_expiracao = datetime.fromisoformat(data_expiracao_raw.replace("Z", "+00:00"))
    if data_expiracao.tzinfo is None:
        data_expiracao = data_expiracao.replace(tzinfo=timezone.utc)

    leilao = LeilaoMonitorado(
        processo_id=processo_id,
        produto_id=uuid.UUID(str(payload["produtoId"])),
        modo=payload["modo"],
        data_expiracao=data_expiracao,
        status="monitorando",
    )
    db.add(leilao)
    db.commit()

    logger.info(
        "[FINALIZACAO] Leilão registrado | processo_id=%s | produto=%s | modo=%s | expira=%s",
        processo_id,
        leilao.produto_id,
        leilao.modo,
        data_expiracao.isoformat(),
    )


def registrar_lance_proposta(db: Session, payload: dict):
    """Captura um lance ao receber lance_realizado."""
    processo_id = uuid.UUID(str(payload["processoId"]))

    leilao = (
        db.query(LeilaoMonitorado)
        .filter(LeilaoMonitorado.processo_id == processo_id)
        .first()
    )
    if not leilao:
        logger.warning(
            "[FINALIZACAO] Lance ignorado — processo não monitorado | processo_id=%s", processo_id
        )
        return

    proposta = LanceProposta(
        leilao_monitorado_id=leilao.id,
        lance_id=uuid.UUID(str(payload["lanceId"])),
        empresa_id=uuid.UUID(str(payload["empresaId"])),
        valor_unitario=Decimal(str(payload["valorUnitario"])),
        quantidade=Decimal(str(payload.get("quantidade", 1))),
    )
    db.add(proposta)
    db.commit()

    logger.info(
        "[FINALIZACAO] Proposta capturada | lance_id=%s | processo=%s | empresa=%s | valor=%.4f",
        proposta.lance_id,
        processo_id,
        proposta.empresa_id,
        proposta.valor_unitario,
    )


def _selecionar_vencedor(
    propostas: list[LanceProposta], modo: str
) -> LanceProposta | None:
    if not propostas:
        return None
    # leilao_direto  → maior valor_unitario vence
    # leilao_reverso → menor valor_unitario vence
    return sorted(
        propostas, key=lambda p: p.valor_unitario, reverse=(modo == "leilao_direto")
    )[0]


def finalizar_leilao(db: Session, leilao: LeilaoMonitorado) -> dict | None:
    """Seleciona vencedor, persiste NegociacaoFinalizada e retorna dados para publicação."""
    propostas = (
        db.query(LanceProposta)
        .filter(LanceProposta.leilao_monitorado_id == leilao.id)
        .all()
    )

    total = len(propostas)

    if not propostas:
        neg = NegociacaoFinalizada(
            processo_id=leilao.processo_id,
            produto_id=leilao.produto_id,
            modo=leilao.modo,
            status="SEM_LANCES",
            total_candidatos=0,
        )
        db.add(neg)
        leilao.status = "sem_lances"
        db.commit()
        db.refresh(neg)

        logger.warning(
            "[FINALIZACAO] Encerrado SEM propostas | processo_id=%s | produto=%s | modo=%s",
            leilao.processo_id,
            leilao.produto_id,
            leilao.modo,
        )
        return {"negociacao": neg, "vencedor": None}

    vencedor = _selecionar_vencedor(propostas, leilao.modo)

    for p in sorted(
        propostas, key=lambda p: p.valor_unitario, reverse=(leilao.modo == "leilao_direto")
    ):
        marcador = ">>> VENCEDOR" if p.id == vencedor.id else "    candidato"
        logger.info(
            "[FINALIZACAO] %s | empresa=%s | valor=%.4f | lance_id=%s",
            marcador,
            p.empresa_id,
            p.valor_unitario,
            p.lance_id,
        )

    neg = NegociacaoFinalizada(
        processo_id=leilao.processo_id,
        produto_id=leilao.produto_id,
        modo=leilao.modo,
        status="FECHADA",
        empresa_vencedora_id=vencedor.empresa_id,
        valor_final=vencedor.valor_unitario,
        total_candidatos=total,
    )
    db.add(neg)
    leilao.status = "finalizado"
    db.commit()
    db.refresh(neg)

    logger.info(
        "[FINALIZACAO] Negociação fechada | id=%s | processo=%s | produto=%s | modo=%s | "
        "vencedor=%s | valor=%.4f | candidatos=%d",
        neg.id,
        leilao.processo_id,
        leilao.produto_id,
        leilao.modo,
        vencedor.empresa_id,
        float(vencedor.valor_unitario),
        total,
    )

    return {"negociacao": neg, "vencedor": vencedor}
