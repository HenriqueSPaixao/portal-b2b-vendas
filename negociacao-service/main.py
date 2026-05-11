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
    logger.info("[NEGOCIACAO] Tabela processo_negociacao verificada.")

    consumer_task = asyncio.create_task(consumir())
    logger.info("[NEGOCIACAO] Consumer Kafka iniciado em background.")

    yield

    consumer_task.cancel()
    try:
        await consumer_task
    except asyncio.CancelledError:
        pass

    await stop_producer()
    logger.info("[NEGOCIACAO] Serviço encerrado.")


app = FastAPI(
    title="Negociação Service — Portal B2B",
    description=(
        "Responsável pelas negociações diretas (modo 'direto': oferta = demanda). "
        "Consome modo_negociacao_definido, registra o processo e permite fechamento via API. "
        "Publica negociacao_fechada ao concluir. "
        "Leilões (leilao_direto | leilao_reverso) são gerenciados pelo leilao-service. "
        "Tabela oficial: processo_negociacao."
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
    return {"status": "negociacao-service online", "domain": "processo_negociacao (direto)"}
