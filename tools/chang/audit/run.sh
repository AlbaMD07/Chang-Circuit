#!/bin/sh
# Run one of Dubai's audit tools (tools/dubai/*.py, by module name) or a KMT module on Aragón's shipped package,
# without editing either project (constitution Art. 12): Aragón's env, TRACK_JSON = the ship code (paul_ricard),
# Dubai's tools and KMT's audit tools on the path, KMT's modules through Aragón's import hook (kmt_run.py).
#   sh tools/chang/audit/run.sh <module> [args...]      (paths absolute; DUBAI=<Dubai-Autodrome checkout>)
R="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$R" && . tools/chang/env.sh
export TRACK_JSON="${TRACK_JSON_AUDIT:-$R/tracks/buriram/track.json}"
D="${DUBAI:-$R/../Dubai-Autodrome}"
K="$R/vendor/kuwait-f1-mod/tools"
export PYTHONPATH="$PYTHONPATH:$R/tools/chang/audit:$R/tools/chang/dubai:$D/tools/dubai:$K/camtrack:$K/audit/community/audit:$K/telemetry:$R/tools/chang"
cd "$K/package" && exec "$PY" "$R/tools/chang/kmt_run.py" "$@"
