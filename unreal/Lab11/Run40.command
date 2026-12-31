#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p Reports
py="${NOVA_PYTHON:-$HOME/ml-environments/physical-ai/bin/python}"
case "${1:-editor}" in
 test) exec "$py" -m unittest discover -s Tools -q ;;
 verify) exec "$py" Tools/check40.py ;;
 validate) exec "$py" Tools/validate40.py ;;
 editor) ;;
 *) echo "Usage: Run40.command [editor|test|validate|verify]" >&2; exit 2 ;;
esac
if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject .*Live40' >/dev/null; then
 echo 'The live editor is already running.'
 exit 0
fi
stage="${NOVA_STAGE:-$PWD}"
if [[ "$stage" == "$PWD" ]]; then
 if pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject' >/dev/null; then
   stage=$(mktemp -d "$HOME/Library/Caches/NOVA40.XXXXXX")
   cp -R Source Content Config compile.sh NOVA1_Simulation.uproject "$stage/"
 fi
 (cd "$stage" && bash compile.sh)
fi
echo "$stage" > Reports/stage40.txt
mkdir -p "$stage/Reports"
"$py" Tools/live40.py "$stage/Reports" >Reports/live40.log 2>&1 &
producer=$!
trap 'kill "$producer" 2>/dev/null || true' EXIT
for i in {1..200}; do
 kill -0 "$producer" || exit 1
 [[ -s "$stage/Reports/live40.bin" ]] && break
 sleep .1
done
[[ -s "$stage/Reports/live40.bin" ]]
open -n "/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app" --args "$stage/NOVA1_Simulation.uproject" -NovaReplay26 -Recovery27 -Mission29 -Live40 -NoSplash -NoP4 -ModelContextProtocolPort=8050 -abslog="$stage/Reports/Editor40.log"
# Stop only this launcher’s worker when the editor closes.
while kill -0 "$producer" 2>/dev/null; do
 if ! pgrep -f '[U]nrealEditor .*NOVA1_Simulation.uproject .*Live40' >/dev/null; then
   exit 0
 fi
 sleep 3
done
wait "$producer"
