#!/bin/bash
set -e

# Run database migrations before starting the app
echo "Running database migrations..."
flask db upgrade || echo "No migrations to run (or db not initialized yet)"

# Import séjours data (idempotent — clears and re-imports)
if [ -f data/Séjour\ avec\ CategorieChambre\ AMU.xlsx ]; then
  echo "Importing séjours hospitaliers..."
  python import_sejours.py || echo "Séjours import skipped"
fi

# Import prescripteurs (idempotent — upserts all records)
if [ -f data/BasePrescripteurs_18022024_INAM.xlsx ]; then
  echo "Importing prescripteurs..."
  python import_prescripteurs.py || echo "Prescripteurs import skipped"
fi

# Import TNS referential data (idempotent — upserts all records)
if ls data/tns/*.xlsx 1>/dev/null 2>&1; then
  echo "Importing TNS referential data..."
  flask import-tns --file-type all || echo "TNS import skipped"
fi

# Create default API user if env vars are set (idempotent)
if [ -n "$API_ADMIN_USER" ] && [ -n "$API_ADMIN_PASSWORD" ]; then
  echo "Ensuring API admin user exists..."
  flask ensure-user "$API_ADMIN_USER" "$API_ADMIN_PASSWORD" --roles admin,manager,user --force
fi

# Execute the CMD
exec "$@"
