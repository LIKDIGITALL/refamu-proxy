#!/usr/bin/env bash
set -euo pipefail

REMOTE_HOST="${REMOTE_HOST:-root@172.30.0.121}"
REMOTE_DB_CONTAINER="${REMOTE_DB_CONTAINER:-siamu_referentiels_db.1.8fszzkwuymej1l43gmypjnoog}"
REMOTE_DB="${REMOTE_DB:-db-ref-prod}"
REMOTE_DB_USER="${REMOTE_DB_USER:-liksoft}"

LOCAL_DB_CONTAINER="${LOCAL_DB_CONTAINER:-siamu_medical_ref-db-1}"
LOCAL_WEB_CONTAINER="${LOCAL_WEB_CONTAINER:-siamu_medical_ref-web-1}"
LOCAL_DB="${LOCAL_DB:-db-ref-prod}"
LOCAL_DB_USER="${LOCAL_DB_USER:-liksoft}"

BACKUP_DIR="${BACKUP_DIR:-backups}"
TS="$(date +%Y%m%d_%H%M%S)"
REMOTE_DUMP="/tmp/siamu_ref_121_${TS}.dump"
LOCAL_DUMP="${BACKUP_DIR}/siamu_ref_121_${TS}.dump"
LOCAL_BACKUP="${BACKUP_DIR}/siamu_medical_ref_local_before_121_pull_${TS}.dump"

mkdir -p "${BACKUP_DIR}"

echo "==> Backup local ${LOCAL_DB} -> ${LOCAL_BACKUP}"
docker exec "${LOCAL_DB_CONTAINER}" sh -lc \
  "pg_dump -U ${LOCAL_DB_USER} -d ${LOCAL_DB} -Fc" > "${LOCAL_BACKUP}"

echo "==> Dump distant ${REMOTE_HOST}:${REMOTE_DB} -> ${REMOTE_DUMP}"
ssh "${REMOTE_HOST}" \
  "docker exec ${REMOTE_DB_CONTAINER} sh -lc 'pg_dump -U ${REMOTE_DB_USER} -d ${REMOTE_DB} -Fc' > ${REMOTE_DUMP} && ls -lh ${REMOTE_DUMP}"

echo "==> Copie locale -> ${LOCAL_DUMP}"
scp "${REMOTE_HOST}:${REMOTE_DUMP}" "${LOCAL_DUMP}"
ls -lh "${LOCAL_DUMP}"

echo "==> Arret temporaire Odoo local"
docker stop "${LOCAL_WEB_CONTAINER}" >/dev/null

echo "==> Restauration locale ${LOCAL_DB}"
docker cp "${LOCAL_DUMP}" "${LOCAL_DB_CONTAINER}:/tmp/siamu_ref_121_latest.dump"
docker exec "${LOCAL_DB_CONTAINER}" sh -lc \
  "dropdb -U ${LOCAL_DB_USER} --if-exists --force ${LOCAL_DB} && createdb -U ${LOCAL_DB_USER} ${LOCAL_DB} && pg_restore -U ${LOCAL_DB_USER} -d ${LOCAL_DB} --clean --if-exists /tmp/siamu_ref_121_latest.dump"

echo "==> Redemarrage Odoo local"
docker start "${LOCAL_WEB_CONTAINER}" >/dev/null

echo "==> Verification rapide"
docker exec "${LOCAL_DB_CONTAINER}" psql -U "${LOCAL_DB_USER}" -d "${LOCAL_DB}" -P pager=off -c "
select count(*) refamu_produits from refamu_produit;
select regime, count(*) from refamu_produit group by regime order by regime;
select count(*) siamu_products from siamu_medical_product;
"

echo "OK: pull/restauration termines."
