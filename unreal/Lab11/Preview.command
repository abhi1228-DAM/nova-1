#!/bin/bash
cd "$(dirname "$0")" || exit 1
"/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$PWD/NOVA1_Simulation.uproject" /Game/NOVA/Maps/NOVA_Laboratory -game "$@" -ModelContextProtocolPort=8011 -windowed -ResX=1280 -ResY=720 -nosplash -nop4 -stdout -ExecCmds="DumpUnbuiltLightInteractions" > Reports/play.log 2>&1
