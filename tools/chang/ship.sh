#!/bin/sh
# Ship a finished package (Chang 40, Road America lesson 32: no step may be skipped): the Swofty addon, the ship gates
# (dbcheck on the manifest, opcheck on the addon, the addon's shape), then the 400 MiB split.  A failed gate removes it.
# Run gates.sh on the package first (lint and the package gates); this is the step after it.
#   sh tools/chang/ship.sh <package dir> <out dir, e.g. builds/b44> <version, e.g. 1.3.4> <README.txt> [--db-sets]
set -e
R="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$R" && . tools/chang/env.sh
P="$1"; D="$2"; V="$3"; RM="$4"; shift 4
$PY tools/chang/make_swofty_chang.py "$P" "$D" "$V" "$RM" "$@"
sh tools/chang/ship_gates.sh "$P" "$D" "$V"
A="$D/Chang International Circuit - ${V}_PRIVATE.swoftyaddon"
if [ "$(stat -c %s "$A")" -gt 419430400 ]; then $PY tools/chang/split_deliver.py "$A" "$D" && rm "$A"; fi
