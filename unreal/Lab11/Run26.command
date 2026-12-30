#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
case "${1:-editor}" in
  test) "$py" -m unittest discover -s Tools -q ;;
  train) "$py" Tools/train26.py ;;
  record) "$py" Tools/replay26.py ;;
  editor)
    if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject.*NovaReplay26' >/dev/null; then
        echo "NOVA replay editor is already open."
        exit 0
    fi
    "$py" Tools/replay26.py
    bash compile.sh
    open -n "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app" --args "$PWD/NOVA1_Simulation.uproject" -NovaReplay26 -NoSplash -NoP4
    ;;
  *) echo "Choose editor, test, train or record" >&2; exit 2 ;;
esac
