import asyncio
import json
import logging
import os

from aiokafka import AIOKafkaConsumer

from database import SessionLocal
from services.negociacao_service import processar_modo_negociacao

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPICS = ["modo_negociacao_definido"]

logger = logging.getLogger(__name__)


async def consumir():
    consumer = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id="negociacao-service-group",
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
    )

    await consumer.start()
    logger.info("[NEGOCIACAO] Consumer iniciado | tópicos=%s", TOPICS)

    try:
        async for msg in consumer:
            evento = msg.value
            payload = evento.get("payload", {})
            event_id = evento.get("eventId", "?")
            modo = payload.get("modoNegociacao", "?")

            logger.info(
                "[NEGOCIACAO] Evento recebido | topic=%s | eventId=%s | modo=%s | produto=%s",
                msg.topic,
                event_id,
                modo,
                payload.get("produtoId"),
            )

            if modo != "direto":
                logger.info(
                    "[NEGOCIACAO] Modo '%s' não é negociação direta | ignorando.", modo
                )
                continue

            db = SessionLocal()
            try:
                await processar_modo_negociacao(db, payload)
            except Exception as exc:
                logger.error(
                    "[NEGOCIACAO] Falha ao processar %s | eventId=%s | erro=%s",
                    msg.topic,
                    event_id,
                    exc,
                    exc_info=True,
                )
                db.rollback()
            finally:
                db.close()
    except asyncio.CancelledError:
        logger.info("[NEGOCIACAO] Consumer cancelado, encerrando.")
    finally:
        await consumer.stop()
        logger.info("[NEGOCIACAO] Consumer encerrado.")
