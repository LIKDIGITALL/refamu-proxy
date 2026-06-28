"""
RefAMU Patient Ingest Configuration
=====================================
Configuration for the patient ingest consumer that receives patient data
from CARDAMU instances (TNS, CNSS, etc.) via RabbitMQ.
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


class PatientIngestConfig:
    """Central configuration for the patient ingest service."""

    # ---- RabbitMQ connection ----
    RABBITMQ_HOST = os.getenv("RABBITMQ_HOST")
    RABBITMQ_PORT = os.getenv("RABBITMQ_PORT", "5672")
    RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
    RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")
    RABBITMQ_VHOST = os.getenv("RABBITMQ_VHOST", "refamu")
    RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")

    # ---- Topic exchange for patient ingestion ----
    EXCHANGE_NAME = os.getenv("PATIENT_INGEST_EXCHANGE", "refamu.patient.ingest")

    # ---- 2 Lanes: sync (single patient) + bulk (batch import) ----
    LANES = [
        LaneConfig(
            name="ingest",
            binding="patient.sync.#",
            queue=os.getenv("PATIENT_INGEST_QUEUE", "refamu.patient.ingest_q"),
            prefetch=int(os.getenv("PATIENT_INGEST_PREFETCH", "10")),
        ),
        LaneConfig(
            name="bulk_ingest",
            binding="patient.bulk.#",
            queue=os.getenv("PATIENT_BULK_INGEST_QUEUE", "refamu.patient.bulk_ingest_q"),
            prefetch=int(os.getenv("PATIENT_BULK_INGEST_PREFETCH", "2")),
        ),
    ]

    # ---- Bridge exchange for downstream Odoo instances ----
    BRIDGE_EXCHANGE = os.getenv("BRIDGE_EXCHANGE", "siamu.bridge")
    BRIDGE_ENABLED = os.getenv("BRIDGE_ENABLED", "true").lower() in ("true", "1", "yes")

    # ---- SIAMU refdata exchange for clients that consume siamu_patients ----
    SIAMU_REFDATA_EXCHANGE = os.getenv("SIAMU_REFDATA_EXCHANGE", "siamu.refdata.events")
    SIAMU_REFDATA_ENABLED = os.getenv("SIAMU_REFDATA_ENABLED", "true").lower() in ("true", "1", "yes")

    # ---- Database ----
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql://prestaplus:prestaplus@localhost:5432/prestaplus",
    )

    # ---- Thread pool for sync DB queries ----
    DB_THREAD_POOL_SIZE = int(os.getenv("DB_THREAD_POOL_SIZE", "4"))

    # ---- Health check HTTP server ----
    HEALTH_PORT = int(os.getenv("PATIENT_INGEST_HEALTH_PORT", "8082"))

    # ---- Publisher URL for downstream notifications ----
    PUBLISHER_URL = os.getenv("PUBLISHER_URL", "http://localhost:8080")

    # ---- Logging ----
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
