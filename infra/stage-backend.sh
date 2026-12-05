#!/bin/sh
# Builds the backend build context in a fresh folder, for `railway up <dir>`.
# Exhibition folders are gitignored (DECISIONS: never in git), so a GitHub
# build cannot see them; this copies only what the server reads at runtime.
#
#   EXHIBITION_DIRS=proposals/yi-in-sang-2026 infra/stage-backend.sh /tmp/docentalk-api
#   railway up /tmp/docentalk-api
set -eu
out=${1:?usage: infra/stage-backend.sh <new-folder outside the repo>}
[ -e "$out" ] && { echo "$out already exists" >&2; exit 1; }
cd "$(dirname "$0")/.."

mkdir -p "$out/infra" "$out/proposals" "$out/data/processed"
cp pyproject.toml uv.lock "$out/"
cp infra/backend.Dockerfile "$out/Dockerfile"  # Railway builds a root Dockerfile
cp infra/start-backend.sh "$out/infra/"
rsync -a --exclude /backend/tests --exclude __pycache__ --exclude .pytest_cache backend "$out/"
cp data/processed/*.jsonl data/processed/_SUCCESS.json "$out/data/processed/"

for dir in $(echo "${EXHIBITION_DIRS:-}" | tr ',' ' '); do
  case "$dir" in proposals/*) ;; *) echo "$dir must be under proposals/" >&2; exit 1 ;; esac
  mkdir -p "$out/$dir/data" "$out/$dir/images"
  cp "$dir/data/DATABASE" "$out/$dir/data/"
  cp -R "$dir/data/processed" "$out/$dir/data/"
  cp -R "$dir/images/files" "$out/$dir/images/"
done
du -sh "$out"
