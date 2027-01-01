#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
if (( $# )); then
  "${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}" -c 'import sys;sys.path.insert(0,"Tools");from sort310 import order;order(sys.argv[1])' "$*"
fi
if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject .*Sort310' >/dev/null; then
 if (( $# )); then
   stage=$(cat Reports/stage310.txt)
   printf '%s\n' "$*" > "$stage/Reports/task310.tmp"
   mv "$stage/Reports/task310.tmp" "$stage/Reports/task310.txt"
   echo "Queued for next scene: $*"
 else
   echo 'The live editor is already running.'
 fi
 exit 0
fi
stage="${NOVA_STAGE:-$PWD}"
if [[ "$stage" == "$PWD" ]]; then
 if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject' >/dev/null || lsof -t "$stage/Reports/live40.lock" >/dev/null 2>&1; then
   stage=$(mktemp -d "$HOME/Library/Caches/NOVA40.XXXXXX")
   cp -R Source Content Config compile.sh NOVA1_Simulation.uproject "$stage/"
 fi
 (cd "$stage" && bash compile.sh)
fi
mkdir -p "$stage/Reports"
echo "$stage" > Reports/stage310.txt
rm -f "$stage/Reports/ack310.txt" "$stage/Reports/pose310.bin"
"${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}" Tools/sort310.py "$stage/Reports" "$@" >Reports/controller310.log 2>&1 &
worker=$!
trap 'kill "$worker" 2>/dev/null || true' EXIT
for i in {1..300}; do
    kill -0 "$worker" || exit 1
    [[ -s "$stage/Reports/pose310.bin" ]] && break
    sleep .1
done
[[ -s "$stage/Reports/pose310.bin" ]]
open -n "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app" --args "$stage/NOVA1_Simulation.uproject" -Hands306 -Grip307 -Vision309 -Sort310 '-ExecCmds=r.MotionBlurQuality 0,r.DepthOfFieldQuality 0,r.ScreenPercentage 100' "-ini:EditorSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False" -NoSplash -NoP4 -ModelContextProtocolPort=8061 -abslog="$stage/Reports/Sort310.log"

wait "$worker"
