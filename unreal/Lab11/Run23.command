#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
case "${1:-live}" in
  test) "$py" -m unittest discover -s Tools -q ;;
  bench) "$py" Tools/stance23.py --bench ;;
  live) bash compile.sh && "$py" Tools/stance23.py --live ;;
  *) echo "Choose live, test or bench" >&2; exit 2 ;;
esac
