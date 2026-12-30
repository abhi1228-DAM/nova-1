#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
mkdir -p Reports/v119
for layout in 021 012 102 120 201 210; do
  echo "Layout $layout"
  "$py" Tools/cell19.py --layout "$layout"
  cp Reports/live19.json "Reports/v119/$layout.json"
  grep 'LogTemp: Display: CELL END' Reports/play.log > "Reports/v119/$layout.log"
  if [[ $layout == 021 ]]; then cp Reports/{result19,lift19}.png Reports/v119/; fi
done
