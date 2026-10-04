#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
if [ -z "${PRISMIO:-}" ]; then
    if [ -x "$ROOT/../Prismio/prismio/.prismio/build/release/prismio" ]; then
        PRISMIO="$ROOT/../Prismio/prismio/.prismio/build/release/prismio"
    else
        PRISMIO=prismio
    fi
fi

cd "$ROOT"
"$PRISMIO" build --release
./tools/smoke.sh
