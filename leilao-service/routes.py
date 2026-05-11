from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import SessionLocal
from models import ProcessoNegociacao
from schemas import (
    LanceCreate,
    LanceResponse,
    ProcessoNegociacaoDetalheResponse,
    ProcessoNegociacaoResponse,
)
from services.leilao_service import ranking_lances, registrar_lance

router = APIRouter(prefix="/leiloes", tags=["Leilões"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get(
    "/",
    response_model=list[ProcessoNegociacaoResponse],
    summary="Listar leilões",
    description="Retorna todos os processos de negociação via leilão, do mais recente ao mais antigo.",
)
def listar(db: Session = Depends(get_db)):
    return (
        db.query(ProcessoNegociacao)
        .order_by(ProcessoNegociacao.data_inicio.desc())
        .all()
    )


@router.get(
    "/{processo_id}",
    response_model=ProcessoNegociacaoDetalheResponse,
    summary="Detalhe do leilão com lances",
)
def detalhe(processo_id: UUID, db: Session = Depends(get_db)):
    processo = (
        db.query(ProcessoNegociacao)
        .filter(ProcessoNegociacao.id == processo_id)
        .first()
    )
    if not processo:
        raise HTTPException(status_code=404, detail="Leilão não encontrado.")
    return processo


@router.get(
    "/{processo_id}/ranking",
    response_model=list[LanceResponse],
    summary="Ranking de lances",
    description=(
        "leilao_direto → ordem decrescente (maior valor_unitario vence). "
        "leilao_reverso → ordem crescente (menor valor_unitario vence)."
    ),
)
def ranking(processo_id: UUID, db: Session = Depends(get_db)):
    processo = (
        db.query(ProcessoNegociacao)
        .filter(ProcessoNegociacao.id == processo_id)
        .first()
    )
    if not processo:
        raise HTTPException(status_code=404, detail="Leilão não encontrado.")
    return ranking_lances(db, processo_id, processo.modo)


@router.post(
    "/{processo_id}/lances",
    response_model=LanceResponse,
    status_code=201,
    summary="Registrar lance",
    description="Envia um lance para um leilão ABERTO e publica lance_realizado no Kafka.",
)
async def novo_lance(
    processo_id: UUID, dados: LanceCreate, db: Session = Depends(get_db)
):
    try:
        return await registrar_lance(
            db, processo_id, dados.empresa_id, dados.valor_unitario, dados.quantidade
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
