#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/eden/env.sh
exec "$EDEN_PY" -u -m abotn_bench.renderer "$@"
