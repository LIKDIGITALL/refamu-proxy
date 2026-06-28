FROM python:3.12-slim

WORKDIR /app

# System deps (postgresql-client for pg_dump/psql used by backup/restore)
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Non-root user for security
RUN useradd --create-home appuser

# Copy application (owned by appuser)
COPY --chown=appuser:appuser app.py config.py extensions.py models.py auth.py decorators.py db_api.py admin_api.py api_docs.py consumer.py bridge_publisher.py import_sejours.py import_prescripteurs.py import_icd.py import_ald.py backup_restore.py import_service.py docs_api.py patient_sync.py seed_togo_admin.py price_dimension_utils.py hospitalisation_room_types.py prestaplus_ramo_import.py ./
COPY --chown=appuser:appuser tns/ ./tns/
COPY --chown=appuser:appuser migrations/ ./migrations/
COPY --chown=appuser:appuser data/ ./data/
COPY --chown=appuser:appuser docs/ ./docs/
COPY --chown=appuser:appuser entrypoint.sh .
RUN chmod +x entrypoint.sh

# Ensure backups directory exists and is writable by appuser
# Must be created before USER switch so volume mount inherits ownership
RUN mkdir -p /app/backups && chown appuser:appuser /app/backups
VOLUME /app/backups

USER appuser

EXPOSE 5001

ENTRYPOINT ["./entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "1", "--threads", "4", "--timeout", "120", "app:create_app()"]
