from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import SessionLocal
from models import ProcessoNegociacao
from schemas import FecharNegociacaoRequest, ProcessoNegociacaoResponse
from services.negociacao_service import fechar_negociacao

router = APIRouter(prefix="/negociacoes", tags=["Negociações Diretas"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get(
    "/",
    response_model=list[ProcessoNegociacaoResponse],
    summary="Listar processos de negociação direta",
    description="Retorna todos os processos de negociação no modo 'direto' (oferta = demanda).",
)
def listar(db: Session = Depends(get_db)):
    return (
        db.query(ProcessoNegociacao)
        .order_by(ProcessoNegociacao.data_inicio.desc())
        .all()
    )


@router.get(
    "/{processo_id}",
    response_model=ProcessoNegociacaoResponse,
    summary="Detalhe do processo de negociação",
)
def detalhe(processo_id: UUID, db: Session = Depends(get_db)):
    neg = (
        db.query(ProcessoNegociacao)
        .filter(ProcessoNegociacao.id == processo_id)
        .first()
    )
    if not neg:
        raise HTTPException(status_code=404, detail="Negociação não encontrada.")
    return neg


@router.post(
    "/{processo_id}/fechar",
    response_model=ProcessoNegociacaoResponse,
    summary="Fechar negociação direta",
    description=(
        "Registra o valor acordado, fecha o processo e publica negociacao_fechada no Kafka. "
        "Apenas processos com status ABERTO podem ser fechados."
    ),
)
async def fechar(
    processo_id: UUID,
    dados: FecharNegociacaoRequest,
    db: Session = Depends(get_db),
):
    try:
        return await fechar_negociacao(db, processo_id, dados.valor_acordado)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
