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
from services.scheduler import encerrar_leiloes_expirados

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
    logger.info("[LEILAO] Tabelas processo_negociacao e lance verificadas.")

    consumer_task = asyncio.create_task(consumir())
    scheduler_task = asyncio.create_task(encerrar_leiloes_expirados())
    logger.info("[LEILAO] Consumer Kafka e scheduler iniciados.")

    yield

    consumer_task.cancel()
    scheduler_task.cancel()
    for task in [consumer_task, scheduler_task]:
        try:
            await task
        except asyncio.CancelledError:
            pass

    await stop_producer()
    logger.info("[LEILAO] Serviço encerrado.")


app = FastAPI(
    title="Leilão Service — Portal B2B",
    description=(
        "Gerencia leilões (leilao_direto | leilao_reverso). "
        "Consome modo_negociacao_definido, cria processo_negociacao, "
        "aceita lances via API e publica leilao_iniciado e lance_realizado. "
        "Tabelas oficiais: processo_negociacao, lance."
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
    return {"status": "leilao-service online", "domain": "processo_negociacao (leiloes)"}
