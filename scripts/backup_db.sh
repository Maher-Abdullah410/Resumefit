#!/usr/bin/env bash
# Daily PostgreSQL backup script with 7-day retention (NFR reliability requirement).
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
DATABASE_URL="${DATABASE_URL:?Set DATABASE_URL before running backup_db.sh}"

mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%d_%H%M%S)"
OUT_FILE="$BACKUP_DIR/resumefit_${STAMP}.sql.gz"

# Strip SQLAlchemy driver suffix if present (postgresql+psycopg:// -> postgresql://)
PG_URI="${DATABASE_URL/postgresql+psycopg:/postgresql:}"

pg_dump "$PG_URI" | gzip > "$OUT_FILE"
find "$BACKUP_DIR" -name "resumefit_*.sql.gz" -type f -mtime +"$RETENTION_DAYS" -delete

echo "Backup written to $OUT_FILE (retaining ${RETENTION_DAYS} days)."
