#!/usr/bin/env bash
# Encrypted PostgreSQL backup (policy: infra/backup-policy.yaml).
# Secrets come from the environment only; the archive is AES-256 encrypted.
set -euo pipefail
cd "$(dirname "$0")/.."
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_DIR="${BACKUP_DIR:-backups}"
mkdir -p "$OUT_DIR"
PGPASSWORD="${PGPASSWORD:-}" pg_dump "${DATABASE_URL:?DATABASE_URL is required}" -Fc > "$OUT_DIR/abu_ali_${STAMP}.dump"
if [ -n "${BACKUP_ENCRYPTION_KEY_FILE:-}" ]; then
  openssl enc -aes-256-cbc -salt -pbkdf2 -in "$OUT_DIR/abu_ali_${STAMP}.dump" \
    -out "$OUT_DIR/abu_ali_${STAMP}.dump.enc" -pass file:"$BACKUP_ENCRYPTION_KEY_FILE"
  shred -u "$OUT_DIR/abu_ali_${STAMP}.dump"
  echo "Encrypted backup: $OUT_DIR/abu_ali_${STAMP}.dump.enc"
else
  echo "WARNING: BACKUP_ENCRYPTION_KEY_FILE unset — unencrypted dump written (dev only)"
fi
