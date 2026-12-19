#!/usr/bin/env bash
# Manage the local CityNav services.
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/eden/env.sh
source scripts/lib/studio.sh
studio_main citynav "$@"
