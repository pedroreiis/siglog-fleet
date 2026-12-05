"""Consumidor dos eventos externos do Fleet.

Uso no ambiente Docker: python -m scripts.consumer
Cada eventId é gravado antes da ação para garantir idempotência.
"""
import json
import os
import sys
import pika
from src.db import transaction


def handle(channel, method, _, body):
    event = json.loads(body); event_id = event["eventId"]; data = event.get("data", {})
    with transaction() as db:
        inserted = db.execute("INSERT INTO processed_events (event_id) VALUES (%s) ON CONFLICT DO NOTHING RETURNING event_id", (event_id,)).fetchone()
        if not inserted:
            channel.basic_ack(method.delivery_tag); return
        key = method.routing_key
        if key == "crm.pedido.criado":
            db.execute("INSERT INTO rotas (pedido_id,origem,destino,modal,status) VALUES (%s,%s,%s,%s,'PENDENTE') ON CONFLICT DO NOTHING", (data.get("pedidoId"), data.get("origem", "A definir"), data.get("destino", "A definir"), data.get("modal", "RODOVIARIO")))
        elif key == "wms.carga.pronta":
            db.execute("UPDATE viagens SET liberada=true WHERE id=%s", (data.get("viagemId"),))
        elif key == "people.motorista.escalado":
            db.execute("UPDATE viagens SET motorista_id=%s WHERE id=%s", (data.get("motoristaId"), data.get("viagemId")))
    channel.basic_ack(method.delivery_tag)


def main():
    url = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
    conn = pika.BlockingConnection(pika.URLParameters(url)); ch = conn.channel()
    ch.exchange_declare(exchange="siglog.events", exchange_type="topic", durable=True)
    ch.queue_declare(queue="fleet.inbox", durable=True)
    for key in ("crm.pedido.criado", "wms.carga.pronta", "people.motorista.escalado"):
        ch.queue_bind(queue="fleet.inbox", exchange="siglog.events", routing_key=key)
    ch.basic_qos(prefetch_count=10); ch.basic_consume(queue="fleet.inbox", on_message_callback=handle)
    ch.start_consuming()


if __name__ == "__main__": main()

