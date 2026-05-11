import logging
import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from kafka.producer import publicar_evento
from models import EstadoMercado

logger = logging.getLogger(__name__)


def _calcular_modo(demanda: Decimal, oferta: Decimal) -> str:
    """
    Regra oficial (doc_bd.md):
    oferta == demanda → direto
    demanda > oferta  → leilao_direto
    oferta > demanda  → leilao_reverso
    """
    if oferta == demanda:
        return "direto"
    if demanda > oferta:
        return "leilao_direto"
    return "leilao_reverso"


def _get_or_create(db: Session, produto_id: uuid.UUID) -> EstadoMercado:
    estado = (
        db.query(EstadoMercado)
        .filter(EstadoMercado.produto_id == produto_id)
        .first()
    )
    if not estado:
        estado = EstadoMercado(
            produto_id=produto_id,
            total_demanda=Decimal("0"),
            total_oferta=Decimal("0"),
        )
        db.add(estado)
        db.flush()
    return estado


async def _atualizar_e_publicar(db: Session, estado: EstadoMercado, contexto: str):
    modo = _calcular_modo(estado.total_demanda, estado.total_oferta)
    estado.modo_negociacao = modo
    db.commit()
    db.refresh(estado)

    logger.info(
        "[MERCADO] %s | produto=%s | demanda=%.4f | oferta=%.4f | MODO=%s",
        contexto,
        estado.produto_id,
        estado.total_demanda,
        estado.total_oferta,
        modo,
    )

    await publicar_evento(
        "modo_negociacao_definido",
        {
            "produtoId": str(estado.produto_id),
            "totalDemanda": float(estado.total_demanda),
            "totalOferta": float(estado.total_oferta),
            "modoNegociacao": modo,
        },
    )


async def processar_demanda_criada(db: Session, payload: dict):
    produto_id = uuid.UUID(str(payload["produtoId"]))
    quantidade = Decimal(str(payload.get("quantidadeDesejada") or payload.get("quantidade", 0)))

    estado = _get_or_create(db, produto_id)
    estado.total_demanda += quantidade

    logger.info(
        "[MERCADO] demanda_criada | produto=%s | +demanda=%.4f", produto_id, quantidade
    )
    await _atualizar_e_publicar(db, estado, "demanda_criada")


async def processar_fornecimento_criado(db: Session, payload: dict):
    produto_id = uuid.UUID(str(payload["produtoId"]))
    quantidade = Decimal(str(payload.get("quantidadeDisponivel") or payload.get("quantidade", 0)))

    estado = _get_or_create(db, produto_id)
    estado.total_oferta += quantidade

    logger.info(
        "[MERCADO] fornecimento_criado | produto=%s | +oferta=%.4f", produto_id, quantidade
    )
    await _atualizar_e_publicar(db, estado, "fornecimento_criado")


async def processar_estoque_atualizado(db: Session, payload: dict):
    produto_id = uuid.UUID(str(payload["produtoId"]))
    quantidade = Decimal(
        str(payload.get("quantidadeDisponivel") or payload.get("quantidade", 0))
    )

    estado = _get_or_create(db, produto_id)
    oferta_anterior = estado.total_oferta
    estado.total_oferta = quantidade

    logger.info(
        "[MERCADO] estoque_atualizado | produto=%s | oferta_anterior=%.4f | nova_oferta=%.4f",
        produto_id,
        oferta_anterior,
        quantidade,
    )
    await _atualizar_e_publicar(db, estado, "estoque_atualizado")
