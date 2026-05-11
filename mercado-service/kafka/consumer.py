import asyncio
import json
import logging
import os

from aiokafka import AIOKafkaConsumer

from database import SessionLocal
from services.mercado_service import (
    processar_demanda_criada,
    processar_estoque_atualizado,
    processar_fornecimento_criado,
)

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPICS = ["demanda_criada", "fornecimento_criado", "estoque_atualizado"]

logger = logging.getLogger(__name__)

_HANDLERS = {
    "demanda_criada": processar_demanda_criada,
    "fornecimento_criado": processar_fornecimento_criado,
    "estoque_atualizado": processar_estoque_atualizado,
}


async def consumir():
    consumer = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id="mercado-service-group",
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
    )

    await consumer.start()
    logger.info("[MERCADO] Consumer iniciado | tópicos=%s", TOPICS)

    try:
        async for msg in consumer:
            event_type = msg.topic
            evento = msg.value
            payload = evento.get("payload", {})
            event_id = evento.get("eventId", "?")

            logger.info(
                "[MERCADO] Evento recebido | topic=%s | eventId=%s", event_type, event_id
            )

            handler = _HANDLERS.get(event_type)
            if handler is None:
                logger.warning("[MERCADO] Tópico sem handler: %s", event_type)
                continue

            db = SessionLocal()
            try:
                await handler(db, payload)
            except Exception as exc:
                logger.error(
                    "[MERCADO] Falha ao processar %s | eventId=%s | erro=%s",
                    event_type,
                    event_id,
                    exc,
                    exc_info=True,
                )
                db.rollback()
            finally:
                db.close()
    except asyncio.CancelledError:
        logger.info("[MERCADO] Consumer cancelado, encerrando.")
    finally:
        await consumer.stop()
        logger.info("[MERCADO] Consumer encerrado.")
