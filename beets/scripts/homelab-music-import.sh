#!/usr/bin/env bash
set -euo pipefail

INBOX_DIR="/srv/media/inbox"
LOCK_FILE="/tmp/homelab-music-import.lock"

if [ -z "$(find "$INBOX_DIR" -maxdepth 3 -type f \( -iname "*.mp3" -o -iname "*.flac" -o -iname "*.m4a" -o -iname "*.ogg" -o -iname "*.opus" \) 2>/dev/null)" ]; then
    exit 0
fi

exec 9>"$LOCK_FILE"
flock -n 9 || exit 0

sleep 10
docker exec beets beet import -q -s /downloads
find "$INBOX_DIR" -mindepth 1 -type d -empty -delete
