#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
case "${1:-editor}" in
 test) "$py" -m unittest discover -s Tools -q ;;
 push) "$py" Tools/push28.py ;;
 tasks) "$py" Tools/bench28.py ;;
 record) "$py" Tools/replay28.py ;;
 editor)
    if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject' >/dev/null; then
        echo "A NOVA Editor session is running. Existing playback left open."
        exit 0
    fi
    "$py" Tools/replay28.py
    bash compile.sh
    open -n "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app" --args "$PWD/NOVA1_Simulation.uproject" -NovaReplay26 -Recovery27 -Resume28 -NoSplash -NoP4
    ;;
 *) echo "Choose editor, record, test, tasks or push" >&2; exit 2 ;;
esac
