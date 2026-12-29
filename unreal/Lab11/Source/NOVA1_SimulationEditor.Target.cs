using UnrealBuildTool;
public class NOVA1_SimulationEditorTarget : TargetRules {
 public NOVA1_SimulationEditorTarget(TargetInfo Target) : base(Target) {
 Type=TargetType.Editor; DefaultBuildSettings=BuildSettingsVersion.Latest; ExtraModuleNames.Add("NovaMotion");
 }}
