#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ARTLOG_FLUTTER_ROOT="${ARTLOG_FLUTTER_ROOT:-$PWD/.vercel/cache/flutter}"
ARTLOG_FLUTTER_BIN="$ARTLOG_FLUTTER_ROOT/bin/flutter"
# Preview deployments (branches) have no Firebase web config on Vercel; build them
# in preview-catalog mode with API auth so the static /mock/ pages can be reviewed.
if [ "${VERCEL_ENV:-}" = "preview" ] && [ -z "${FIREBASE_API_KEY:-}" ]; then
  export ARTLOG_DEMO=true AUTH_PROVIDER=api
fi
node scripts/write-build-defines.mjs
"$ARTLOG_FLUTTER_BIN" build web --release --dart-define-from-file=.dart-defines.vercel.json
