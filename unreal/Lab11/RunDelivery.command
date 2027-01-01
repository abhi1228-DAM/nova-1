#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject .*Delivery400' >/dev/null; then
 echo 'The live editor is already running.'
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
echo "$stage" > Reports/stage400.txt
rm -f "$stage/Reports/ack400.txt" "$stage/Reports/pose400.bin"
"${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}" Tools/delivery40.py "$stage/Reports" >Reports/controller400.log 2>&1 &
worker=$!
trap 'kill "$worker" 2>/dev/null || true' EXIT
for i in {1..300}; do
    kill -0 "$worker" || exit 1
    [[ -s "$stage/Reports/pose400.bin" ]] && break
    sleep .1
done
[[ -s "$stage/Reports/pose400.bin" ]]
open -n "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app" --args "$stage/NOVA1_Simulation.uproject" -Hands306 -Grip307 -Vision309 -Delivery400 '-ExecCmds=r.MotionBlurQuality 0,r.DepthOfFieldQuality 0,r.ScreenPercentage 100' "-ini:EditorSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False" -NoSplash -NoP4 -ModelContextProtocolPort=8062 -abslog="$stage/Reports/Delivery400.log"

wait "$worker"
