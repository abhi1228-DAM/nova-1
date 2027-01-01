#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "Grip307.h"
#include "NovaTask.generated.h"
UCLASS()
class ANovaHUD : public AHUD {
 GENERATED_BODY()
public:
 virtual void DrawHUD() override;
};
class UProceduralMeshComponent;
class UStaticMeshComponent;
UCLASS()
class ANovaTask : public AGameModeBase
{
 GENERATED_BODY()
public:
 ANovaTask();
 virtual void BeginPlay() override;
 virtual void Tick(float DeltaSeconds) override;
 friend class ANovaHUD;
private:
 UProceduralMeshComponent* Parts[16]={};
 UStaticMeshComponent* Hand306[2][17]={};
 bool Delivery400=false;
 UStaticMeshComponent* Crossing400=nullptr;
 int Shots400=0;
 bool Sort310=false;
 bool Vision309=false;
 int Sequence309=0;
 double Delay309=0;
 FString Pending309;
 UStaticMeshComponent* Pads309[2][15]={};
 TArray<double> Rigid308;
 int Row308=0;
 FGrip307 Grip307;
 bool Physics307=false;
 int Shots306=0;
 UStaticMeshComponent* Objects[3]={};
 bool AtGoal[3]={},Paused=false,FaultNext=false,Fault=false;
 int Active=-1,Item=0,Done=0,Job=0,Phase=1,Locked=0,Pending=-1;
 double Time=0,Clock=0,Error=0,MaxError=0;
 FVector Start,End,Frozen;
 FVector Arm(int side,FVector goal,double grip);
 void Walk(double dt);
 class ACameraActor* LabCam=nullptr;
 FVector ViewPos=FVector::ZeroVector;
 FQuat ViewRot=FQuat::Identity;
 UStaticMeshComponent* Pads[7]={};
 class USceneCaptureComponent2D* Sensor=nullptr;
 UStaticMeshComponent* Barrier=nullptr;
 int Verify=0,Mission=1;
 FString Items;
 int RotationSlots=1,BatchIndex=0,Retries=0,Drops=0;
 double HoldSeconds=0;
 bool Scan(bool monitor=false);
 int Requested=1,Gripper=-1,SuiteStep=0;
 bool Started=false,Waiting=false,MovingGate=false,Shuffle=false;
 double GateTime=0,Checking=0,GateSide=15;
 double Route=0,ScanTime=0;
 FVector Target=FVector::ZeroVector;
 int Profile=0,Cursor=0;
 double WalkTime=0;
 bool Walking=true,Recording=false;
 TArray<int32> Demo;
 bool Unified=false,GateFault=false;
 int Stage20=0;
 bool Learned21=false;
 bool Adaptive22=false,Correcting22=false;
 double Force22=0;
 int Frame21=0;
 double Age21=0,Blend21=0;
 bool Advance21(double dt);
 void MissionStep(double dt);
 FString CellToken,CellLabel=TEXT("INITIALISING");
 UStaticMeshComponent* Jaws[2]={};
 UStaticMeshComponent* WristShell[3]={};
 UStaticMeshComponent* PalmRail[3]={};
 UStaticMeshComponent* FingerMount[2][3]={};
 UStaticMeshComponent* Brace=nullptr;
 int CellFrame=0,CellScan=0;
 double CellWait=0,CellTime=0;
 bool CellDone=false,CellShot=false;
 void CellStep(double dt);
 FString BalanceToken;
 TArray<double> Trace26;
 int Frame26=0,Laps26=0;
 bool Freeze26=false,Slow26=false;
 double Acc26=0;
 FString Order303;
 bool Demo304=false,Teaching304=false;
 int First304=-1,Stroke304=0;
 FIntPoint Cursor304=FIntPoint(0,0);
 TArray<FIntPoint> Path304;
 FString Samples304,Source304;
 bool Sorting302=false;
 UStaticMeshComponent* Green302=nullptr;
 UStaticMeshComponent* Gate302=nullptr;
 bool Live40=false,Drop40=true,Restart40=false;
 int LastHandShot=0;
 int LastStage30=-1;
 int Push40=35;
 float Wait40=0;
 void Replay26(float dt);
 bool CrossHold=false;
 int BalanceTick=0,BalanceResult=0;
 double BalanceWait=0,BalanceClock=0,TiltDeg=0,DriftCm=0,PushN=0;
 void BalanceStep(double dt);
 void ResetTask();
 void Plan();
};
