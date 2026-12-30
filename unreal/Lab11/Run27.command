#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
case "${1:-editor}" in
  test) "$py" -m unittest discover -s Tools -q ;;
  push) "$py" Tools/bench27.py ;;
  floor) "$py" Tools/getup27.py ;;
  contact) "$py" Tools/contact27.py ;;
  record) "$py" Tools/replay27.py ;;
  editor)
    if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject' >/dev/null; then
        echo "The NOVA project is already open. Existing session left running."
        exit 0
    fi
    "$py" Tools/replay27.py
    bash compile.sh
    open -n "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app" --args "$PWD/NOVA1_Simulation.uproject" -NovaReplay26 -Recovery27 -NoSplash -NoP4
    ;;
  *) echo "Choose editor, test, push, floor, contact or record" >&2; exit 2 ;;
esac
