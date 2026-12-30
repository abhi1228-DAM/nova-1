#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
"$py" -c 'import gymnasium, numpy, mujoco'
case "${1:-demo}" in
 test) "$py" -m unittest discover -s Tools -q; exit ;;
 demo|suite) ;;
 *) echo 'Use demo [layout], suite or test.'; exit 2 ;;
esac
bash compile.sh || { tail -50 Reports/compile.log; exit 1; }
if [[ "${1:-demo}" == suite ]]; then
    for scenario in push jam blind; do "$py" Tools/mission20.py --case "$scenario"; done
    "$py" Tools/mission20.py --layout 120
    "$py" Tools/mission20.py --layout 021
else
    "$py" Tools/mission20.py --layout "${2:-021}"
fi
