import asyncio
import logging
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


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("[MERCADO] Tabela estado_mercado verificada/criada.")

    task = asyncio.create_task(consumir())
    logger.info("[MERCADO] Consumer Kafka iniciado em background.")

    yield

    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

    await stop_producer()
    logger.info("[MERCADO] Serviço encerrado.")


app = FastAPI(
    title="Mercado Service — Portal B2B",
    description=(
        "Consome eventos de demanda e oferta, calcula o modo de negociação "
        "(venda_direta | leilao_direto | leilao_reverso) e publica modo_negociacao_definido."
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
    return {"status": "mercado-service online"}
