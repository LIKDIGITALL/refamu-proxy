FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Non-root user for security
RUN useradd --create-home appuser

# Copy application (owned by appuser)
COPY --chown=appuser:appuser app.py config.py extensions.py models.py auth.py decorators.py db_api.py admin_api.py api_docs.py consumer.py import_sejours.py import_prescripteurs.py ./
COPY --chown=appuser:appuser tns/ ./tns/
COPY --chown=appuser:appuser migrations/ ./migrations/
COPY --chown=appuser:appuser data/ ./data/
COPY --chown=appuser:appuser entrypoint.sh .
RUN chmod +x entrypoint.sh

USER appuser

EXPOSE 5001

ENTRYPOINT ["./entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "4", "--timeout", "30", "app:create_app()"]
