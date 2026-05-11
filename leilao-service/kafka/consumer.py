import asyncio
import json
import logging
import os

from aiokafka import AIOKafkaConsumer

from database import SessionLocal
from services.leilao_service import criar_leilao

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPICS = ["modo_negociacao_definido"]

logger = logging.getLogger(__name__)


async def consumir():
    consumer = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id="leilao-service-group",
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
    )

    await consumer.start()
    logger.info("[LEILAO] Consumer iniciado | tópicos=%s", TOPICS)

    try:
        async for msg in consumer:
            evento = msg.value
            payload = evento.get("payload", {})
            event_id = evento.get("eventId", "?")
            modo = payload.get("modoNegociacao", "?")

            logger.info(
                "[LEILAO] Evento recebido | topic=%s | eventId=%s | modo=%s | produto=%s",
                msg.topic,
                event_id,
                modo,
                payload.get("produtoId"),
            )

            db = SessionLocal()
            try:
                await criar_leilao(db, payload)
            except Exception as exc:
                logger.error(
                    "[LEILAO] Falha ao processar %s | eventId=%s | erro=%s",
                    msg.topic,
                    event_id,
                    exc,
                    exc_info=True,
                )
                db.rollback()
            finally:
                db.close()
    except asyncio.CancelledError:
        logger.info("[LEILAO] Consumer cancelado, encerrando.")
    finally:
        await consumer.stop()
        logger.info("[LEILAO] Consumer encerrado.")
