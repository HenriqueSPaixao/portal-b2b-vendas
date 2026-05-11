import json
import os
import uuid
from datetime import datetime, timezone

from aiokafka import AIOKafkaProducer

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

_producer: AIOKafkaProducer | None = None


async def get_producer() -> AIOKafkaProducer:
    global _producer
    if _producer is None:
        _producer = AIOKafkaProducer(
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
        await _producer.start()
    return _producer


async def stop_producer():
    global _producer
    if _producer:
        await _producer.stop()
        _producer = None


async def publicar_evento(event_type: str, payload: dict, correlation_id: str | None = None):
    producer = await get_producer()
    evento = {
        "eventId": str(uuid.uuid4()),
        "eventType": event_type,
        "eventVersion": "1.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "finalizacao-service",
        "correlationId": correlation_id or str(uuid.uuid4()),
        "payload": payload,
    }
    await producer.send_and_wait(event_type, evento)
    return evento
