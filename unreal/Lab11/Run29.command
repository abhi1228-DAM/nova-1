#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
case "${1:-editor}" in
 test) exec "$py" -m unittest discover -s Tools -q ;;
 bench) exec "$py" Tools/bench29.py --bench ;;
 record) exec "$py" Tools/bench29.py ;;
 editor)
 if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject' >/dev/null; then
   echo "Existing editor left open. Relaunch manually for a new recording."
   exit 0
 fi
 "$py" Tools/bench29.py
 bash compile.sh
 open -n "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app" --args "$PWD/NOVA1_Simulation.uproject" -NovaReplay26 -Recovery27 -Mission29 -NoSplash -NoP4 -ModelContextProtocolPort=8049 ;;
 *) echo "Usage: Run29.command [editor|test|bench|record]" >&2; exit 2 ;;
esac
