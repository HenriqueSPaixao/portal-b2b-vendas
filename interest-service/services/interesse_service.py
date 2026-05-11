from sqlalchemy.orm import Session

from kafka.producer import publicar_evento
from models import Demanda
from schemas import DemandaCreate


def criar_demanda(db: Session, dados: DemandaCreate) -> Demanda:
    demanda = Demanda(
        empresa_comprador_id=dados.empresa_comprador_id,
        produto_id=dados.produto_id,
        quantidade_desejada=dados.quantidade_desejada,
        endereco_destino_id=dados.endereco_destino_id,
        is_recorrente=dados.is_recorrente,
        data_proxima_geracao=dados.data_proxima_geracao,
        status="ABERTA",
    )
    db.add(demanda)
    db.commit()
    db.refresh(demanda)
    return demanda


def listar_demandas(db: Session) -> list[Demanda]:
    return db.query(Demanda).order_by(Demanda.data_cadastro.desc()).all()


async def registrar_e_publicar(db: Session, dados: DemandaCreate) -> Demanda:
    demanda = criar_demanda(db, dados)

    payload = {
        "idDemanda": str(demanda.id),
        "empresaCompradorId": str(demanda.empresa_comprador_id),
        "produtoId": str(demanda.produto_id),
        "quantidadeDesejada": float(demanda.quantidade_desejada),
        "isRecorrente": demanda.is_recorrente,
        "status": demanda.status,
    }
    if demanda.endereco_destino_id:
        payload["enderecoDestinoId"] = str(demanda.endereco_destino_id)

    await publicar_evento("demanda_criada", payload)
    return demanda
