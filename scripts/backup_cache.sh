#!/usr/bin/env bash
# Back up the local SQLite content cache from the running api container.
# Schedule via cron: 0 3 * * * /opt/dungeoncodex/scripts/backup_cache.sh
set -euo pipefail

BACKUP_DIR="/opt/dungeoncodex/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p "$BACKUP_DIR"

echo "[backup_cache] Creating SQLite online backup..."
podman exec dungeoncodex-api python -c "
import sqlite3, os
src_path = os.getenv('CACHE_DB_PATH', '/cache/cache.db')
src = sqlite3.connect(src_path)
dst = sqlite3.connect('/cache/cache_backup_tmp.db')
src.backup(dst)
dst.close()
src.close()
print(f'Backup complete from {src_path}')
"

podman cp dungeoncodex-api:/cache/cache_backup_tmp.db \
    "$BACKUP_DIR/cache_$TIMESTAMP.db"

echo "[backup_cache] Saved to $BACKUP_DIR/cache_$TIMESTAMP.db"

# Remove backups older than 30 days
find "$BACKUP_DIR" -name "cache_*.db" -mtime +30 -delete
echo "[backup_cache] Old backups pruned."
