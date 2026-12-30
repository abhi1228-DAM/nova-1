#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
case "${1:-live}" in
  test) "$py" -m unittest discover -s Tools -q ;;
  train) "$py" Tools/body24.py ;;
  bench) "$py" Tools/stride24.py ;;
  assist) "$py" Tools/assist24.py ;;
  live) bash compile.sh && "$py" Tools/live24.py --seed "${2:-29094}" ;;
  *) echo "Choose live, test, train, bench or assist" >&2; exit 2 ;;
esac
