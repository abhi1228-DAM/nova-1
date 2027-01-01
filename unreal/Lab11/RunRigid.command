#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject .*Rigid308' >/dev/null; then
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
echo "$stage" > Reports/stage308.txt
"${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}" Tools/grip308.py "$stage/Reports"
open -n "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app" --args "$stage/NOVA1_Simulation.uproject" -Hands306 -Grip307 -Rigid308 '-ExecCmds=r.MotionBlurQuality 0,r.DepthOfFieldQuality 0,r.ScreenPercentage 100' "-ini:EditorSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False" -NoSplash -NoP4 -ModelContextProtocolPort=8059 -abslog="$stage/Reports/Rigid308.log"
