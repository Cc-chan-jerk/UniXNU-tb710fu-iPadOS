#!/usr/bin/env bash
# Mandatory wrapper for every tb710fu.py call.
# It binds TB_WORK to THIS repository so check/backup/flash records never land in tb710fu-hyperos/work/.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export TB_WORK="$ROOT/work"
exec python3 "$ROOT/../tb710fu-hyperos/tools/tb710fu.py" "$@"
