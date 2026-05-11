import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Demanda Service — Portal B2B",
    description="Placeholder — registra demandas de compra e publica demanda_criada. Em desenvolvimento.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health"])
def health():
    return {
        "status": "demanda-service online",
        "version": "placeholder",
        "kafka": os.getenv("KAFKA_BOOTSTRAP_SERVERS", "não configurado"),
        "database": os.getenv("DATABASE_URL", "não configurado"),
    }
