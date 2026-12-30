#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
case "${1:-live}" in
  test) "$py" -m unittest discover -s Tools -q ;;
  train) "$py" Tools/train25.py ;;
  bench) "$py" Tools/bench25.py ;;
  crouch) "$py" Tools/stand25.py ;;
  floor) "$py" Tools/rise25.py ;;
  live) bash compile.sh && "$py" Tools/live25.py --seed "${2:-29094}" ;;
  *) echo "Choose live, test, train, bench, crouch or floor" >&2; exit 2 ;;
esac
