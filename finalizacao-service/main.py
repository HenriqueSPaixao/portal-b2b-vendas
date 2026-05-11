import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
from kafka.consumer import consumir
from kafka.producer import stop_producer
from routes import router
from services.scheduler import verificar_negociacoes_pendentes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)

logger = logging.getLogger(__name__)

_DISABLE_DDL = os.getenv("DISABLE_CREATE_ALL", "false").lower() == "true"


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not _DISABLE_DDL:
        Base.metadata.create_all(bind=engine)
    logger.info("[FINALIZACAO] Tabelas internas verificadas.")

    consumer_task = asyncio.create_task(consumir())
    scheduler_task = asyncio.create_task(verificar_negociacoes_pendentes())
    logger.info("[FINALIZACAO] Consumer Kafka e scheduler de finalização iniciados.")

    yield

    consumer_task.cancel()
    scheduler_task.cancel()
    for task in [consumer_task, scheduler_task]:
        try:
            await task
        except asyncio.CancelledError:
            pass

    await stop_producer()
    logger.info("[FINALIZACAO] Serviço encerrado.")


app = FastAPI(
    title="Finalização Service — Portal B2B",
    description=(
        "Monitora leilões via leilao_iniciado e lance_realizado. "
        "Ao expirar o prazo, seleciona o vencedor, persiste a negociação finalizada "
        "e publica negociacao_fechada e pedido_criado. "
        "Tabelas internas: leilao_monitorado, lance_proposta, negociacao_finalizada."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/", tags=["Health"])
def health():
    return {"status": "finalizacao-service online", "domain": "monitoramento e finalização de leilões"}
