import asyncio
import json
import logging
import os

from aiokafka import AIOKafkaConsumer

from database import SessionLocal
from services.finalizacao_service import registrar_lance_proposta, registrar_leilao

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPICS = ["leilao_iniciado", "lance_realizado"]

logger = logging.getLogger(__name__)

_HANDLERS = {
    "leilao_iniciado": registrar_leilao,
    "lance_realizado": registrar_lance_proposta,
}


async def consumir():
    consumer = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id="finalizacao-service-group",
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
    )

    await consumer.start()
    logger.info("[FINALIZACAO] Consumer iniciado | tópicos=%s", TOPICS)

    try:
        async for msg in consumer:
            evento = msg.value
            payload = evento.get("payload", {})
            event_id = evento.get("eventId", "?")

            logger.info(
                "[FINALIZACAO] Evento recebido | topic=%s | eventId=%s",
                msg.topic,
                event_id,
            )

            handler = _HANDLERS.get(msg.topic)
            if handler is None:
                logger.warning("[FINALIZACAO] Tópico sem handler: %s", msg.topic)
                continue

            db = SessionLocal()
            try:
                handler(db, payload)
            except Exception as exc:
                logger.error(
                    "[FINALIZACAO] Falha ao processar %s | eventId=%s | erro=%s",
                    msg.topic,
                    event_id,
                    exc,
                    exc_info=True,
                )
                db.rollback()
            finally:
                db.close()
    except asyncio.CancelledError:
        logger.info("[FINALIZACAO] Consumer cancelado, encerrando.")
    finally:
        await consumer.stop()
        logger.info("[FINALIZACAO] Consumer encerrado.")
