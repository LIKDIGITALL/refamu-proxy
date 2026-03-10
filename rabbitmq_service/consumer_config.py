"""
RefAMU Consumer Configuration
==============================
3-lane topology configuration for the RabbitMQ consumer service.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class LaneConfig:
    """Configuration for a single processing lane."""

    def __init__(self, name: str, binding: str, queue: str, prefetch: int):
        self.name = name
        self.binding = binding
        self.queue = queue
        self.prefetch = prefetch


class ConsumerConfig:
    """Central configuration for the consumer service."""

    # ---- RabbitMQ connection (reuse same env vars as publisher) ----
    RABBITMQ_HOST = os.getenv("RABBITMQ_HOST")
    RABBITMQ_PORT = os.getenv("RABBITMQ_PORT", "5672")
    RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
    RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")
    RABBITMQ_VHOST = os.getenv("RABBITMQ_VHOST", "refamu")
    RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")

    # ---- Topic exchange name ----
    EXCHANGE_NAME = os.getenv("CONSUMER_EXCHANGE", "refamu.request")

    # ---- 3 Lanes ----
    LANES = [
        LaneConfig(
            name="fast",
            binding="refamu.fast.#",
            queue=os.getenv("CONSUMER_FAST_QUEUE", "refamu.fast_q"),
            prefetch=int(os.getenv("CONSUMER_FAST_PREFETCH", "20")),
        ),
        LaneConfig(
            name="normal",
            binding="refamu.normal.#",
            queue=os.getenv("CONSUMER_NORMAL_QUEUE", "refamu.normal_q"),
            prefetch=int(os.getenv("CONSUMER_NORMAL_PREFETCH", "10")),
        ),
        LaneConfig(
            name="bulk",
            binding="refamu.bulk.#",
            queue=os.getenv("CONSUMER_BULK_QUEUE", "refamu.bulk_q"),
            prefetch=int(os.getenv("CONSUMER_BULK_PREFETCH", "2")),
        ),
    ]

    # ---- Database ----
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql://prestaplus:prestaplus@localhost:5432/prestaplus",
    )

    # ---- Thread pool for sync DB queries ----
    DB_THREAD_POOL_SIZE = int(os.getenv("DB_THREAD_POOL_SIZE", "4"))

    # ---- Health check HTTP server ----
    HEALTH_PORT = int(os.getenv("CONSUMER_HEALTH_PORT", "8081"))

    # ---- Logging ----
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
