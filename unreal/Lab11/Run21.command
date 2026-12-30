#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
if [[ "${1:-}" == test ]]; then
    "$py" -m unittest discover -s Tools -q
    exit
fi
blue='Move the blue cylinder then the red cube'
red='Move the red cube then the blue cylinder'
bash compile.sh || { tail -50 Reports/compile.log; exit 1; }
if [[ "${1:-}" == suite ]]; then
    for order in "$blue" "$red"; do
        "$py" Tools/mission20.py --instruction "$order"
    done
    "$py" Tools/mission20.py --instruction "$blue" --case blind
    "$py" Tools/mission20.py --instruction "$blue" --case jam
else
    "$py" Tools/mission20.py --instruction "${1:-$blue}" --layout "${2:-021}"
fi
