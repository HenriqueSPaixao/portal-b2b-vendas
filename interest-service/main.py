import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
from routes import router
from kafka.producer import stop_producer

# Em produção (banco compartilhado), desabilitar DDL via env DISABLE_CREATE_ALL=true
_DISABLE_DDL = os.getenv("DISABLE_CREATE_ALL", "false").lower() == "true"


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not _DISABLE_DDL:
        Base.metadata.create_all(bind=engine)
    yield
    await stop_producer()


app = FastAPI(
    title="Demanda Service — Portal B2B",
    description=(
        "Registra demandas de compra (interesse de compra de um comprador) "
        "e publica demanda_criada no Kafka. "
        "Tabela oficial: demanda. Não armazena dados de produto nem de empresa."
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
    return {"status": "interest-service online", "domain": "demanda"}
