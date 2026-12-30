#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
"$py" Tools/test_recovery22.py
if [[ "${1:-demo}" == test ]]; then exit 0; fi
mkdir -p Reports
bash compile.sh || { tail -50 Reports/compile.log; exit 1; }
"$py" Tools/mission20.py --adaptive --instruction "Move the blue cylinder then the red cube" --layout 021
