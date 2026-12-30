#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export NOVA_PYTHON="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
if [[ ! -x "$NOVA_PYTHON" ]]; then
  echo 'Set NOVA_PYTHON to the Python executable in your physical AI environment.'
  exit 1
fi
"$NOVA_PYTHON" -c 'import gymnasium, numpy, mujoco'
case "${1:-demo}" in
  test) "$NOVA_PYTHON" -m unittest discover -s Tools -q; exit ;;
  demo|balance|all|suite) ;;
  *) echo 'Use demo, balance, all, suite or test.'; exit 2 ;;
esac
echo 'Building the Unreal Editor module'
bash compile.sh || { tail -50 Reports/compile.log; exit 1; }
case "${1:-demo}" in
  balance) "$NOVA_PYTHON" Tools/stance19.py ;;
  demo) "$NOVA_PYTHON" Tools/cell19.py --layout "${2:-021}" ;;
  all) "$NOVA_PYTHON" Tools/stance19.py; "$NOVA_PYTHON" Tools/cell19.py --layout "${2:-021}" ;;
  suite) bash Tools/verify19.sh; "$NOVA_PYTHON" Tools/check19.py Reports/v119 ;;
esac
