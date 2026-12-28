#!/usr/bin/env bash
# Restore drill into a DISPOSABLE database (never production).
set -euo pipefail
cd "$(dirname "$0")/.."
TARGET_DB="${RESTORE_TEST_DATABASE_URL:?Set RESTORE_TEST_DATABASE_URL to a disposable database}"
BACKUP_FILE="${1:?Usage: restore_test.sh <backup-file.enc|.dump>}"
case "$BACKUP_FILE" in
  *.enc)
    TMP="$(mktemp)"
    openssl enc -d -aes-256-cbc -pbkdf2 -in "$BACKUP_FILE" -out "$TMP" -pass env:BACKUP_ENCRYPTION_PASSPHRASE
    pg_restore --dbname="$TARGET_DB" --clean --if-exists "$TMP"
    shred -u "$TMP" ;;
  *)
    pg_restore --dbname="$TARGET_DB" --clean --if-exists "$BACKUP_FILE" ;;
esac
echo "Restore drill finished into disposable target."
