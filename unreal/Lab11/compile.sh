#!/bin/bash
cd "$(dirname "$0")" || exit 1
mkdir -p Reports Saved
bash "/Users/Shared/Epic Games/UE_5.9/Engine/Build/BatchFiles/Mac/Build.sh" NOVA1_SimulationEditor Mac Development -Project="$PWD/NOVA1_Simulation.uproject" -NoHotReloadFromIDE -MaxParallelActions=2 -WaitMutex > Reports/compile.log 2>&1
