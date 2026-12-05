#!/bin/sh
# Container start: rebuild Chroma from TiDB vectors (no embedding API cost,
# about 5 s for the main catalog), then serve. Chroma lives only in the
# container, so every start re-syncs and nothing needs a volume.
set -eu
cd /app/backend

python -m scripts.sync_chroma

# Each exhibition has its own DB (data/DATABASE) and Chroma folder.
# The DB guard in scripts compares TIDB_DATABASE, which a full URL bypasses.
if [ -n "${EXHIBITION_DIRS:-}" ] && [ -n "${TIDB_DATABASE_URL:-}" ]; then
  echo "EXHIBITION_DIRS needs TIDB_HOST/... vars, not TIDB_DATABASE_URL" >&2
  exit 1
fi
for dir in $(echo "${EXHIBITION_DIRS:-}" | tr ',' ' '); do
  case "$dir" in /*) ;; *) dir="/app/$dir" ;; esac
  TIDB_DATABASE="$(cat "$dir/data/DATABASE")" CHROMA_PATH="$dir/chroma" \
    DOCENTALK_DATA_DIR="$dir/data" python -m scripts.sync_chroma
done

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" \
  --proxy-headers --forwarded-allow-ips='*'
