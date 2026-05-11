from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import SessionLocal
from models import EstadoMercado
from schemas import EstadoMercadoResponse

router = APIRouter(prefix="/mercado", tags=["Mercado"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get(
    "/",
    response_model=list[EstadoMercadoResponse],
    summary="Listar estado do mercado",
    description="Retorna oferta, demanda e modo de negociação de todos os produtos.",
)
def listar(db: Session = Depends(get_db)):
    return db.query(EstadoMercado).all()


@router.get(
    "/{produto_id}",
    response_model=EstadoMercadoResponse,
    summary="Estado do mercado por produto",
    description="Retorna oferta, demanda e modo de negociação de um produto específico.",
)
def obter(produto_id: UUID, db: Session = Depends(get_db)):
    estado = (
        db.query(EstadoMercado)
        .filter(EstadoMercado.produto_id == produto_id)
        .first()
    )
    if not estado:
        raise HTTPException(
            status_code=404, detail="Produto não encontrado no estado de mercado."
        )
    return estado
