#!/usr/bin/env bash
# Rebuilds the people of the game: people.sh <out dir> [number ...]   (make people). Numbers: draw only the pictures of these. Needs git, node and the Blender package of the Makefile
# Fetches only the avatars and movements in use from Microsoft Rocketbox, about 1 GB, into tools/models/rocketbox (not committed)
set -euo pipefail
out=$(realpath "$1"); shift
cd "$(dirname "$0")"
if [ ! -d rocketbox ]; then
  git clone -q --depth 1 --filter=blob:none --no-checkout https://github.com/microsoft/Microsoft-Rocketbox rocketbox.part
  { grep -oE "'(Adults|Professions)/\w+'" people.mjs | tr -d "'" | sed 's|.*|/Assets/Avatars/&/|'; printf '/Assets/Animations/%s\n' 'all_animations_max_motextr_static/?_idle_neutral_01.max.fbx' 'all_animations_max_motextr_xy/?_walk_neutral.max.fbx' 'all_animations_max_motextr_xy/?_run_neutral.max.fbx'; } | git -C rocketbox.part sparse-checkout set --no-cone --stdin
  git -C rocketbox.part checkout -q
  mv rocketbox.part rocketbox
fi
[ -d node_modules/three ] || npm i --no-save --no-package-lock --silent three@0.170
raw=$(mktemp); trap 'rm -f "$raw"' EXIT
node people.mjs rocketbox "$raw"
.venv/bin/python blender/people.py rocketbox "$raw" "$out" "$@"
