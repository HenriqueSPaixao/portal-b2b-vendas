from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import SessionLocal
from schemas import DemandaCreate, DemandaResponse
from services.interesse_service import listar_demandas, registrar_e_publicar

router = APIRouter(prefix="/demandas", tags=["Demandas"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post(
    "/",
    response_model=DemandaResponse,
    status_code=201,
    summary="Registrar demanda de compra",
    description="Salva a demanda e publica o evento demanda_criada no Kafka.",
)
async def criar(dados: DemandaCreate, db: Session = Depends(get_db)):
    return await registrar_e_publicar(db, dados)


@router.get(
    "/",
    response_model=list[DemandaResponse],
    summary="Listar demandas",
    description="Retorna todas as demandas de compra registradas.",
)
def listar(db: Session = Depends(get_db)):
    return listar_demandas(db)


@router.get(
    "/{demanda_id}",
    response_model=DemandaResponse,
    summary="Detalhe da demanda",
)
def detalhe(demanda_id: UUID, db: Session = Depends(get_db)):
    from models import Demanda
    demanda = db.query(Demanda).filter(Demanda.id == demanda_id).first()
    if not demanda:
        raise HTTPException(status_code=404, detail="Demanda não encontrada.")
    return demanda
