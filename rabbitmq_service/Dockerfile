FROM python:3.11-slim

# Variables d'environnement par défaut
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672/ \
    EXCHANGE_PREFIX=likosapi \
    API_KEY=changeme \
    PORT=8080 \
    LOG_LEVEL=INFO \
    MAX_RETRIES=3 \
    RETRY_DELAY=5

WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copier et installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code de l'application
COPY publisher_service.py .
COPY healthcheck.py .
COPY subscriber_registry.py .
COPY notification_service.py .

# Créer un utilisateur non-root
RUN useradd -m -u 1000 publisher && \
    chown -R publisher:publisher /app

USER publisher

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python healthcheck.py || exit 1

EXPOSE 8080

CMD ["python", "publisher_service.py"]
