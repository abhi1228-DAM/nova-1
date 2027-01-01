#include "CoreMinimal.h"
#include "Modules/ModuleManager.h"
IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, NovaMotion, "NovaMotion");

#if WITH_EDITOR
#include "Editor.h"
#include "LevelEditor.h"
#include "PlayInEditorDataTypes.h"
#include "Containers/Ticker.h"

namespace {
void StartNovaReplay(){
 if(!GIsEditor || IsRunningCommandlet() || (!FParse::Param(FCommandLine::Get(),TEXT("NovaReplay26")) && !FParse::Param(FCommandLine::Get(),TEXT("Hands306"))))return;
 FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float){
    if(!GEditor || !GEditor->GetEditorWorldContext().World())return true;
    if(GEditor->IsPlaySessionInProgress())return false;
    auto* levels=FModuleManager::GetModulePtr<FLevelEditorModule>("LevelEditor");
    if(!levels)return true;
    auto viewport=levels->GetFirstActiveViewport();
    if(!viewport.IsValid())return true;
    FRequestPlaySessionParams params;
    params.DestinationSlateViewport=viewport.ToWeakPtr();
    GEditor->RequestPlaySession(params);
    UE_LOG(LogTemp,Display,TEXT("NOVA26 requested editor playback"));
    return false;
 }),2.f);
}
const FDelegateHandle NovaReplayInit=FCoreDelegates::GetOnPostEngineInit().AddStatic(&StartNovaReplay);
}
#endif
