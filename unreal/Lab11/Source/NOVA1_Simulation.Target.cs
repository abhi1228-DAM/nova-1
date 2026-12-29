using UnrealBuildTool;
public class NOVA1_SimulationTarget : TargetRules {
 public NOVA1_SimulationTarget(TargetInfo Target) : base(Target) {
 Type=TargetType.Game; DefaultBuildSettings=BuildSettingsVersion.Latest; ExtraModuleNames.Add("NovaMotion");
 }}
