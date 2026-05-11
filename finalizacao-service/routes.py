from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import SessionLocal
from models import LeilaoMonitorado, NegociacaoFinalizada
from schemas import (
    LeilaoMonitoradoDetalheResponse,
    LeilaoMonitoradoResponse,
    NegociacaoFinalizadaResponse,
)

router = APIRouter(tags=["Finalização"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get(
    "/leiloes-monitorados",
    response_model=list[LeilaoMonitoradoResponse],
    summary="Listar leilões monitorados",
    description="Retorna todos os processos de leilão capturados via leilao_iniciado.",
)
def listar_leiloes(db: Session = Depends(get_db)):
    return (
        db.query(LeilaoMonitorado)
        .order_by(LeilaoMonitorado.data_captura.desc())
        .all()
    )


@router.get(
    "/leiloes-monitorados/{processo_id}",
    response_model=LeilaoMonitoradoDetalheResponse,
    summary="Detalhe do leilão monitorado com propostas",
)
def detalhe_leilao(processo_id: UUID, db: Session = Depends(get_db)):
    leilao = (
        db.query(LeilaoMonitorado)
        .filter(LeilaoMonitorado.processo_id == processo_id)
        .first()
    )
    if not leilao:
        raise HTTPException(status_code=404, detail="Leilão não encontrado.")
    return leilao


@router.get(
    "/negociacoes-finalizadas",
    response_model=list[NegociacaoFinalizadaResponse],
    summary="Listar negociações finalizadas",
)
def listar_negociacoes(db: Session = Depends(get_db)):
    return (
        db.query(NegociacaoFinalizada)
        .order_by(NegociacaoFinalizada.data_fechamento.desc())
        .all()
    )


@router.get(
    "/negociacoes-finalizadas/{negociacao_id}",
    response_model=NegociacaoFinalizadaResponse,
    summary="Detalhe de uma negociação finalizada",
)
def detalhe_negociacao(negociacao_id: UUID, db: Session = Depends(get_db)):
    neg = (
        db.query(NegociacaoFinalizada)
        .filter(NegociacaoFinalizada.id == negociacao_id)
        .first()
    )
    if not neg:
        raise HTTPException(status_code=404, detail="Negociação não encontrada.")
    return neg
