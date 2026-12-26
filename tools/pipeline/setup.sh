#!/usr/bin/env bash
# Prepares tools/pipeline/work: the folder in which all pipeline scripts are started.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work/{dop,north,south,limes,d20,c20,dem,vt,alkis,dgm1,lod2,preview,stages}
for f in stages/*.gz; do gunzip -c "$f" > "work/${f%.gz}"; done
cp stages/roadarea.wkb work/stages/
echo "Ready. Change to tools/pipeline/work and run: python3 ../<script>.py"
