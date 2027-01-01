#include "NovaTask.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Components/SceneCaptureComponent2D.h"
#include "UnrealClient.h"
#include "Gait.h"
#include "Ankle.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "KismetProceduralMeshLibrary.h"
#include "ProceduralMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "StaticMeshResources.h"
#include "InputCoreTypes.h"
#include "Engine/Canvas.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"

#include "Hands306.h"
ANovaTask::ANovaTask(){HUDClass=ANovaHUD::StaticClass();PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.bStartWithTickEnabled=true;}
namespace {

FQuat Pitch(double a){return FRotator(a,0,0).Quaternion();}
FQuat Yaw(double a){return FRotator(0,a,0).Quaternion();}
double Ease(double t){t=FMath::Clamp(t,0.,1.);return t*t*t*(10+t*(-15+6*t));}
FVector Station(int i,bool goal){return FVector(goal?32.:20.,(i-1)*(goal?32.:14.),117);}
FVector Home(int side){return FVector(23.,side*36.,128.);}
struct FPieceData {
 TArray<FVector> P,N;
 TArray<FVector2D> UV;
 TArray<FProcMeshTangent> T;
 TArray<int32> I;
};
int Segment(FVector p){ if(p.Z<106 && FMath::Abs(p.Y)<22.8)return (p.Y<0?10:13)+(p.Z<42?2:p.Z<84?1:0);
 if(p.Z>165.5 && FMath::Abs(p.Y)<15)return 1;
 if(FMath::Abs(p.Y)<20 || p.Z<84 || p.Z>164)return 0;
 if(p.Y>0)return p.Z>131?7:p.Z>105?8:9;
 if(p.Z>131)return 2;
 if(p.Z>105)return 3;
 if(p.Z>94)return 4;
 return p.Y>-26?6:5;
}
}
void ANovaTask::BeginPlay(){
 Super::BeginPlay();
 FParse::Value(FCommandLine::Get(),TEXT("BalanceSession="),BalanceToken);
 UStaticMeshComponent* Src=nullptr;
 for(TActorIterator<AStaticMeshActor> it(GetWorld());it;++it){
 auto* c=it->GetStaticMeshComponent();
 if(c->GetStaticMesh() && c->GetStaticMesh()->GetName()==TEXT("NOVA_01")){Src=c;break;}}
 if(!Src){UE_LOG(LogTemp,Error,TEXT("NOVA missing mesh"));return;}
 UStaticMesh* Mesh=Src->GetStaticMesh();
 const auto X=Src->GetComponentTransform();
 auto* Rig=GetWorld()->SpawnActor<AActor>();
 for(auto& p:Parts){p=NewObject<UProceduralMeshComponent>(Rig);p->SetMobility(EComponentMobility::Movable);p->SetCollisionEnabled(ECollisionEnabled::NoCollision);p->RegisterComponent();}
 int Counts[16]={};
 const auto& sections=Mesh->GetRenderData()->LODResources[0].Sections;
 for(int k=0;k<sections.Num();++k){
 FPieceData data[16],src;
 UKismetProceduralMeshLibrary::GetSectionFromStaticMesh(Mesh,0,k,src.P,src.I,src.N,src.UV,src.T);
 // Weld matching positions for classification, retaining the original split normals and UVs.
 TMap<FIntVector,int32> welded;
 TArray<int32> parent;
 auto root=[&](int i){while(parent[i]!=i){parent[i]=parent[parent[i]];i=parent[i];}return i;};
 for(int i=0;i<src.P.Num();i++){
 auto& v=src.P[i];v=X.TransformPosition(v);
 FIntVector key(FMath::RoundToInt(v.X*1000),FMath::RoundToInt(v.Y*1000),FMath::RoundToInt(v.Z*1000));
 int* index=welded.Find(key);parent.Add(index?*index:i);if(!index)welded.Add(key,i);}
 for(int i=0;i<src.I.Num();i+=3){
 int r=root(src.I[i]);for(int j=1;j<3;j++)parent[root(src.I[i+j])]=r;}
 TMap<int,FBox> bounds;
 for(int i=0;i<src.P.Num();i++)bounds.FindOrAdd(root(i),FBox(ForceInit))+=src.P[i];
 TArray<int32> remap;remap.Init(-1,src.P.Num());
 for(int i:src.I){
 int part=Segment(bounds.FindChecked(root(i)).GetCenter());
 auto& d=data[part];
 if(remap[i]<0){remap[i]=d.P.Add(src.P[i]);d.N.Add(X.TransformVectorNoScale(src.N[i]));d.UV.Add(src.UV[i]);
 auto tangent=src.T[i];tangent.TangentX=X.TransformVectorNoScale(tangent.TangentX);d.T.Add(tangent);}
 d.I.Add(remap[i]);}
 for(int j=0;j<16;j++){
 auto& d=data[j];if(!d.P.Num())continue;
 int slot=Parts[j]->GetNumSections();
 Parts[j]->CreateMeshSection_LinearColor(slot,d.P,d.I,d.N,d.UV,TArray<FLinearColor>(),d.T,false);
 Parts[j]->SetMaterial(slot,Src->GetMaterial(sections[k].MaterialIndex));Counts[j]+=d.I.Num()/3;}
 }
 for(int i=0;i<16;i++){UE_LOG(LogTemp,Display,TEXT("NOVA link %d triangles %d"),i,Counts[i]);}
 if(!Counts[0]||!Counts[2]||!Counts[3])return;
 Src->SetVisibility(false);Src->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 bool hideStation26=false;
 auto block=[&](FVector loc,FVector size,const TCHAR* path){
 auto* m=NewObject<UStaticMeshComponent>(Rig);m->SetMobility(EComponentMobility::Movable);
 m->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
 m->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,path));m->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 m->RegisterComponent();m->SetWorldLocation(loc);m->SetWorldScale3D(size/100);if(hideStation26)m->SetVisibility(false);return m;};

 for(TActorIterator<AStaticMeshActor> floorIt(GetWorld());floorIt;++floorIt){
 auto* mesh=floorIt->GetStaticMeshComponent();
 FVector v=floorIt->GetActorLocation();
 if(mesh!=Src && v.Z>=5 && v.Z<=22 && (v.Size2D()<1 || FMath::Abs(v.Size2D()-117)<2)){
 mesh->SetVisibility(false);mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 }}
 for(int r=0;r<7;r++){
 auto* tile=NewObject<UStaticMeshComponent>(Rig);
 tile->SetMobility(EComponentMobility::Movable);
 tile->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
 tile->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 tile->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/NOVA/Materials/M_Graphite.M_Graphite")));tile->RegisterComponent();
 tile->SetWorldScale3D(FVector(.318,1.16,.21));
 tile->SetWorldLocation(FVector((r-6)*32+6,0,10.5+NovaGait::pad(r,Profile)));
 Pads[r]=tile;
 }
 const TCHAR* metal=TEXT("/Game/NOVA/Materials/M_Steel.M_Steel");
 const TCHAR* dark=TEXT("/Game/NOVA/Materials/M_Graphite.M_Graphite");
 const TCHAR* mats[]={TEXT("/Game/NOVA/Materials/M_Amber.M_Amber"),TEXT("/Game/NOVA/Materials/M_Teal.M_Teal"),TEXT("/Game/NOVA/Materials/M_Ceramic.M_Ceramic")};
 block(FVector(39,0,10.5),FVector(34,116,21),dark);
 for(int sign:{-1,1}){
 block(FVector(-81,sign*59,9),FVector(274,2,18),metal);
 for(int k=0;k<8;k++)block(FVector(-186+32*k,sign*59,18.3),FVector(24,1.4,.6),mats[1]);
 }
 hideStation26=FParse::Param(FCommandLine::Get(),TEXT("NovaReplay26"));
 block(FVector(27,0,110),FVector(26,84,4),dark);
 block(FVector(27,0,107),FVector(24,82,2),metal);
 for(int side:{-1,1}){
  block(FVector(28,side*36,64),FVector(8,6,84),dark);
  block(FVector(28,side*36,23),FVector(18,10,4),metal);
  block(FVector(40,side*34,110),FVector(.4,9,.5),mats[1]);
 }
 for(int i=0;i<3;i++){
  for(int j=0;j<2;j++){
   FVector pt=Station(i,j);
   block(pt-FVector(0,0,4.6),FVector(10,10,.7),mats[i]);
   block(pt-FVector(0,0,4.15),FVector(9,9,.3),metal);
  }
  Objects[i]=block(Station(i,0),FVector(8),mats[i]);
  if(i)Objects[i]->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,i==1?TEXT("/Engine/BasicShapes/Cylinder.Cylinder"):TEXT("/Engine/BasicShapes/Sphere.Sphere")));
 }
 auto* red=UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")),this);
 red->SetVectorParameterValue(TEXT("Color"),FLinearColor(.72,.006,.009,1));
 Objects[1]->SetMaterial(0,red);
 Objects[1]->SetWorldScale3D(FVector(.066,.066,.08));
 for(int i=0;i<3;i++){
 auto* b=block(FVector(20,0,121.6+i*1.2),FVector(i==0?5:3.4,i==0?5:3.4,1.2),metal);
 b->SetStaticMesh(Objects[1]->GetStaticMesh());
 if(i<2)b->SetMaterial(0,red);
 b->AttachToComponent(Objects[1],FAttachmentTransformRules::KeepWorldTransform);
 }
 hideStation26=false;
 Barrier=block(FVector(-96,15,43),FVector(16,16,44),mats[0]);
 auto* sensor=NewObject<USceneCaptureComponent2D>(Rig);
 Sensor=sensor;
 sensor->ProjectionType=ECameraProjectionMode::Orthographic;
 sensor->OrthoWidth=256;
 sensor->CaptureSource=SCS_SceneDepth;
 sensor->bCaptureEveryFrame=false;sensor->bCaptureOnMovement=false;
 sensor->PrimitiveRenderMode=ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
 sensor->ShowOnlyComponent(Barrier);
 for(auto* obj:Objects)sensor->ShowOnlyComponent(obj);
 auto* rt=NewObject<UTextureRenderTarget2D>(sensor);
 rt->InitCustomFormat(512,512,PF_FloatRGBA,false);
 rt->UpdateResourceImmediate(true);
 sensor->TextureTarget=rt;
 sensor->RegisterComponent();
 sensor->SetWorldLocationAndRotation(FVector(-48,0,260),FRotator(-90,0,0));
 for(TActorIterator<ACameraActor> it(GetWorld());it;++it){
  if(it->GetActorLocation().X>500 && it->GetActorLocation().X<520){
   it->GetRootComponent()->SetMobility(EComponentMobility::Movable);
   LabCam=*it; FVector pos(292,-104,219);
   it->SetActorLocationAndRotation(pos,(FVector(8,0,134)-pos).Rotation());
   auto* c=it->GetCameraComponent();
   c->PostProcessSettings.bOverride_DepthOfFieldFstop=true;
   c->PostProcessSettings.DepthOfFieldFstop=16;
  }
 }
 if(FParse::Param(FCommandLine::Get(),TEXT("Hands306"))){
    Physics307=FParse::Param(FCommandLine::Get(),TEXT("Grip307"));
    Delivery400=FParse::Param(FCommandLine::Get(),TEXT("Delivery400"));
    if(Delivery400){
        block(FVector(26,49,111),FVector(27,66,3.8),dark);
        block(FVector(26,78,66),FVector(8,6,86),metal);
        block(FVector(20,64,112.97),FVector(11,11,.06),mats[1]);
        Crossing400=block(FVector(-80,49,156),FVector(12,12,12),mats[0]);
        Crossing400->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
    }
    Sort310=FParse::Param(FCommandLine::Get(),TEXT("Sort310"));
    if(Sort310){
        for(int j=0;j<3;j++){
            block(FVector(27.8,14*(j-1),112.95),FVector(9.6,9.6,.1),mats[j]);
        }
    }
    Vision309=FParse::Param(FCommandLine::Get(),TEXT("Vision309"));
    if(Vision309){
        for(int handIndex=0;handIndex<2;++handIndex){
            for(int j=0;j<15;++j){
                auto* joint=block(FVector::ZeroVector,FVector(j%3==2?1.2:1.38),j%3==2?dark:metal);
                joint->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
                Pads309[handIndex][j]=joint;
            }
        }
    }else if(FParse::Param(FCommandLine::Get(),TEXT("Rigid308"))){
        TArray<uint8> raw308;
        if(!FFileHelper::LoadFileToArray(raw308,*(FPaths::ProjectDir()/TEXT("Reports/grip308.bin"))) || raw308.Num()!=1200*42*8){
            UE_LOG(LogTemp,Error,TEXT("Invalid V308 trace"));return;
        }
        Rigid308.SetNumUninitialized(1200*42);
        FMemory::Memcpy(Rigid308.GetData(),raw308.GetData(),raw308.Num());
        for(double v:Rigid308)if(!FMath::IsFinite(v)){Rigid308.Reset();return;}
    }
    if(Physics307 && LabCam){
        auto* camera307=LabCam->GetCameraComponent();
        camera307->PostProcessSettings.bOverride_MotionBlurAmount=true;
        camera307->PostProcessSettings.MotionBlurAmount=0;
        camera307->PostProcessSettings.DepthOfFieldFstop=32;
    }
    for(int k:{4,5,6,9})Parts[k]->SetVisibility(false);
    for(const auto& child:Objects[1]->GetAttachChildren())child->SetVisibility(false);
    for(int h=0;h<2;++h){
        for(int n=0;n<17;++n){
            Hand306[h][n]=block(FVector::ZeroVector,FVector(1),n==0?metal:n==1?dark:((n-2)%3==2?dark:metal));
        }
    }
    return;
 }
 FParse::Value(FCommandLine::Get(),TEXT("CellSession="),CellToken);
 if(!CellToken.IsEmpty()){
    Barrier->SetVisibility(false);
    for(const auto& child:Objects[1]->GetAttachChildren())child->SetVisibility(false);
    const FLinearColor colors[]={FLinearColor(.95,.015,.01),FLinearColor(.01,.06,.98),FLinearColor(.02,.88,.025)};
    for(int i=0;i<3;++i){
        auto* mat=UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")),this);
        mat->SetVectorParameterValue(TEXT("Color"),colors[i]);
        Objects[i]->SetMaterial(0,mat);
        Objects[i]->SetWorldScale3D(FVector(.08));
        Objects[i]->SetWorldLocation(FVector(18,(i-1)*14,117));
    }
    for(int i=0;i<2;i++)Jaws[i]=block(FVector(10+16*i,-14,133),FVector(1,5,5),metal);
    sensor->CaptureSource=ESceneCaptureSource::SCS_SceneColorHDR;
    sensor->OrthoWidth=64;
    sensor->SetWorldLocation(FVector(25,0,260));
    if(LabCam){
        FVector eye(270,-164,230);
        LabCam->SetActorLocationAndRotation(eye,(FVector(8,0,135)-eye).Rotation());
    }
 }
 if(FParse::Param(FCommandLine::Get(),TEXT("Cross25")))Brace=block(FVector(-161,0,132),FVector(7,21,14),mats[1]);
 if(FParse::Param(FCommandLine::Get(),TEXT("WideBrace")))Brace=block(FVector(-161,0,111),FVector(13,41,9),metal);
 if(FParse::Param(FCommandLine::Get(),TEXT("NovaReplay26"))){
    TArray<uint8> bytes;
    const bool recovery=FParse::Param(FCommandLine::Get(),TEXT("Recovery27"));
    const bool resume=FParse::Param(FCommandLine::Get(),TEXT("Resume28"));
    const bool task29=FParse::Param(FCommandLine::Get(),TEXT("Mission29"));
    Live40=task29 && FParse::Param(FCommandLine::Get(),TEXT("Live40"));
    Demo304=FParse::Param(FCommandLine::Get(),TEXT("Demo304"));
    Sorting302=Live40 && FParse::Param(FCommandLine::Get(),TEXT("Sort302"));
    const FString tracePath=Live40 ? (FPaths::ProjectDir()/TEXT("Reports/live40.bin")) : FPaths::ProjectDir()/(task29?TEXT("Reports/show29.bin"):resume?TEXT("Reports/show28.bin"):recovery?TEXT("Reports/show27.bin"):TEXT("Reports/show26.bin"));
    if(LabCam && FFileHelper::LoadFileToArray(bytes,*tracePath) && bytes.Num()>0 && (Sorting302?bytes.Num()==912:bytes.Num()%832==0)){
        Trace26.SetNumUninitialized(Sorting302?104:bytes.Num()/8);
        FMemory::Memcpy(Trace26.GetData(),bytes.GetData(),Trace26.Num()*8);
        for(double v:Trace26)if(!FMath::IsFinite(v)){Trace26.Reset();return;}
        Barrier->SetVisibility(false);
        Brace=block(FVector::ZeroVector,FVector(7),mats[0]);
        for(int j=0;j<2;j++)Jaws[j]=block(FVector::ZeroVector,FVector(1.2,6.4,6.6),metal);
        if(task29){
            block(FVector(28,-31,107),FVector(43,38,5),dark);
            for(int side:{-1,1})block(FVector(28+side*17,-31,63.75),FVector(4,31,81.5),metal);
            auto tint=[](UStaticMeshComponent* part,FLinearColor color){
                auto* mat=UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")),part);
                mat->SetVectorParameterValue(TEXT("Color"),color);
                part->SetMaterial(0,mat);
            };
            auto* pad=block(FVector(22,-21.5,109.55),FVector(10,10,.1),metal);
            pad->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
            tint(pad,FLinearColor(.005,.16,.9));
            tint(Brace,FLinearColor(.82,.01,.015));
            if(Sorting302){
                pad->SetWorldLocation(FVector(18,-21,109.55));
                auto* violet=block(FVector(31.5,-21,109.55),FVector(10,10,.1),metal);
                violet->SetStaticMesh(pad->GetStaticMesh());
                tint(violet,FLinearColor(.46,.02,.95));
                Green302=block(FVector::ZeroVector,FVector(7),metal);
                Gate302=block(FVector::ZeroVector,FVector(6.8,6.8,5),metal);
                tint(Green302,FLinearColor(.01,.9,.04));
                tint(Gate302,FLinearColor(1,.75,.01));
            }
            for(auto* jaw:Jaws)jaw->SetWorldScale3D(FVector(.064,.012,.052));
            for(int i=4;i<=6;++i)Parts[i]->SetVisibility(false);
            // Visual parts only. The two jaw contact surfaces remain authoritative.
            auto* cylinder=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
            WristShell[0]=block(FVector::ZeroVector,FVector(8,8,8.6),dark);
            WristShell[1]=block(FVector::ZeroVector,FVector(6.6,6.6,9.2),metal);
            WristShell[2]=block(FVector::ZeroVector,FVector(3.8,3.8,9.5),mats[1]);
            for(auto* shell:WristShell)shell->SetStaticMesh(cylinder);
            PalmRail[0]=block(FVector::ZeroVector,FVector(5.6,19,2.6),mats[2]);
            PalmRail[1]=block(FVector::ZeroVector,FVector(5.9,18.5,1.2),dark);
            PalmRail[2]=block(FVector::ZeroVector,FVector(6,5,.45),mats[1]);
            for(int j=0;j<2;++j){
                FingerMount[j][0]=block(FVector::ZeroVector,FVector(5,2.2,2.8),metal);
                FingerMount[j][1]=block(FVector::ZeroVector,FVector(5.7,1,5.6),mats[2]);
                FingerMount[j][2]=block(FVector::ZeroVector,FVector(3.8,.16,.5),mats[1]);
                Jaws[j]->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,dark));
            }
            UE_LOG(LogTemp,Display,TEXT("NOVA29 mission ready"));
        }
        if(recovery){
            block(FVector(-70,0,22),FVector(320,320,2),metal);
            UE_LOG(LogTemp,Display,TEXT("NOVA27 recovery replay ready"));
        }else block(FVector(-61,0,21.1),FVector(60,116,.2),metal);
        UE_LOG(LogTemp,Display,TEXT("NOVA26 loaded %d frames"),Trace26.Num()/104);
        return;
    }
    UE_LOG(LogTemp,Error,TEXT("NOVA26 missing camera or trace"));
 }
 ResetTask();
 Unified=FParse::Param(FCommandLine::Get(),TEXT("Unified"));
 if(Unified){
    Adaptive22=FParse::Param(FCommandLine::Get(),TEXT("Adaptive22"));
    Learned21=FParse::Param(FCommandLine::Get(),TEXT("Learned21"));
    GateFault=FParse::Param(FCommandLine::Get(),TEXT("JamGate"));
    FString layout;
    FParse::Value(FCommandLine::Get(),TEXT("Layout="),layout);
    if(CellToken!=BalanceToken || CellToken.Len()!=24 || layout.Len()!=3 ||
       !layout.Contains(TEXT("0")) || !layout.Contains(TEXT("1")) || !layout.Contains(TEXT("2")) ||
       !LabCam || !Barrier || !Sensor || Brace){
        UE_LOG(LogTemp,Warning,TEXT("V20 INVALID CONFIG"));
        FPlatformMisc::RequestExit(false);return;
    }
    for(int i=0;i<3;i++)Objects[layout[i]-'0']->SetWorldLocation(FVector(18,(i-1)*14,117));
    for(auto* jaw:Jaws)jaw->SetVisibility(false);
    ViewPos=LabCam->GetActorLocation();ViewRot=LabCam->GetActorQuat();
    UE_LOG(LogTemp,Display,TEXT("V20 START layout=%s"),*layout);
 }
}
void ANovaTask::ResetTask(){
 for(int i=0;i<3;i++){AtGoal[i]=false;Objects[i]->SetWorldLocation(Station(i,0));}
 Time=0;Done=0;Job=0;Pending=-1;FaultNext=false;Paused=false;Clock=0;
 Plan();
}
void ANovaTask::Plan(){
 Item=Pending>=0?Pending:Job%3;Pending=-1;
 Start=Objects[Item]->GetComponentLocation();
 End=Station(Item,!AtGoal[Item]);
 Active=Item==0?-1:Item==2?1:(Job%2?-1:1);
 Fault=Item==1 && (FaultNext || Job%3==1);
 if(Item==1)FaultNext=false;
 Locked=0;Time=0;Error=0;MaxError=0;Frozen=FVector::ZeroVector;
 UE_LOG(LogTemp,Display,TEXT("V04 PLAN job=%d item=%d side=%d fault=%d start=%s goal=%s"),Job,Item,Active,int(Fault),*Start.ToString(),*End.ToString());
}
FVector ANovaTask::Arm(int side,FVector goal,double grip){
 FVector s(0,25*side,152),e(0,29*side,127.5),w(0,30.4*side,104);
 FVector target=goal+FVector(0,0,15)-s;
 double lateral=side*5.4;
 double rho=FMath::Sqrt(FMath::Max(0.,target.X*target.X+target.Y*target.Y-lateral*lateral));
 double yaw=FMath::Atan2(target.Y,target.X)-FMath::Atan2(lateral,rho);
 double cosine=(rho*rho+target.Z*target.Z-24.5*24.5-23.5*23.5)/(2*24.5*23.5);
 double flex=FMath::Acos(FMath::Clamp(cosine,-1.,1.));
 double pitch=FMath::Atan2(rho,-target.Z)-FMath::Atan2(23.5*FMath::Sin(flex),24.5+23.5*FMath::Cos(flex));
 FQuat aim=Yaw(FMath::RadiansToDegrees(yaw)),up=aim*Pitch(FMath::RadiansToDegrees(pitch)),low=aim*Pitch(FMath::RadiansToDegrees(pitch+flex));
 FVector elbow=s+up.RotateVector(e-s),wrist=elbow+low.RotateVector(w-e);
 auto move=[&](int i,FVector pivot,FVector pos,FQuat q){Parts[i]->SetWorldLocationAndRotation(pos-q.RotateVector(pivot),q);};
 int k=side<0?2:7;
 move(k,s,s,up);move(k+1,e,elbow,low);move(k+2,w,wrist,aim);
 if(side<0){
  FVector finger=w+FVector(1,0,-10);
  move(5,finger,wrist+aim.RotateVector(finger-w+FVector(4.8-grip,0,0)),aim*Pitch(-12*grip));
  move(6,w,wrist+aim.RotateVector(FVector(-3,0,-2)),aim*Pitch(8*grip));
 }
 return wrist-FVector(0,0,15);
}
void ANovaTask::Tick(float dt){
 Super::Tick(dt);
 if(Hand306[0][0]){
    auto* player=GetWorld()->GetFirstPlayerController();
    if(player && player->WasInputKeyJustPressed(EKeys::SpaceBar))Paused=!Paused;
    if(player && player->WasInputKeyJustPressed(EKeys::R)){Time=0;Item=0;Grip307=FGrip307{};Paused=false;Locked=0;}
    if(!Paused)Time+=FMath::Clamp(double(dt),0.,.05);
    if(Vision309){
        Delay309+=dt;
        if(player && player->WasInputKeyJustPressed(EKeys::P))Pending309=TEXT("push");
        if(player && player->WasInputKeyJustPressed(EKeys::G))Pending309=TEXT("open");
        if(player && player->WasInputKeyJustPressed(EKeys::R))Pending309=TEXT("reset");
        if(Paused || Locked)return;
        const FString folder309=FPaths::ProjectDir()/TEXT("Reports");
        TArray<uint8> packet309;
        double values309[66]={};
        const int width310=Delivery400?50:Sort310?66:45;
        if(!FFileHelper::LoadFileToArray(packet309,*(folder309/(Delivery400?TEXT("pose400.bin"):Sort310?TEXT("pose310.bin"):TEXT("pose309.bin")))) || packet309.Num()!=int32(width310*sizeof(double)))return;
        FMemory::Memcpy(values309,packet309.GetData(),width310*sizeof(double));
        for(double v:values309)if(!FMath::IsFinite(v))return;
        if(values309[width310-1]<=Sequence309 || values309[width310-1]>2000000000 || values309[0]<0 || values309[0]>2 || values309[42]<0 || values309[42]>5)return;
        const int next309=int(values309[width310-1]);
        const FString response=FString::Printf(TEXT("%d %s"),next309,Pending309.IsEmpty()?TEXT("tick"):*Pending309);
        if(!FFileHelper::SaveStringToFile(response,*(folder309/(Delivery400?TEXT("ack400.txt"):Sort310?TEXT("ack310.txt"):TEXT("ack309.txt"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))return;
        if(next309%100==0 || !Pending309.IsEmpty())UE_LOG(LogTemp,Display,TEXT("LIVE309 %s phase %.0f"),*response,values309[42]);
        Pending309.Reset();
        Sequence309=next309;
        Delay309=0;
        Rigid308.SetNumUninitialized(width310);
        FMemory::Memcpy(Rigid308.GetData(),values309,width310*sizeof(double));
        Item=int(values309[0]);
    }else if(!Rigid308.IsEmpty()){
        if(Time>=24)Time-=24;
        Row308=FMath::Clamp(int(Time*50),0,1199);
        Item=Row308/400;
    }else if(Time>=9){Time-=9;Item=(Item+1)%3;Grip307=FGrip307{};}
    const double* data308=Rigid308.IsEmpty()?nullptr:Rigid308.GetData()+42*Row308;
    auto point308=[&](int index){return FVector(data308[index],data308[index+1],data308[index+2])*100.;};
    auto p=Hands306::sample(Time);
    if(data308){
        FVector middle=FVector::ZeroVector;
        for(int i=0;i<10;++i)middle+=point308(12+3*i)*.1;
        p.x=middle.X;p.z=middle.Z+.3;
        p.close=FMath::Clamp(data308[2]/8.,0.,1.);
        p.spread=2.8*(1-p.close);
        if(Sort310 && data308[42]==3 && !(Shots306 & (1<<Item))){
            Shots306|=1<<Item;
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("sort310-%d.png"),Item),false,false);
        }
        if(Delivery400){
            int bit400=data308[42]==3?1:data308[42]==5?2:data308[42]==4?4:0;
            if(bit400 && !(Shots400 & bit400)){
                Shots400|=bit400;
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("delivery-%d.png"),bit400),false,false);
            }
        }
        if(!Delivery400 && !Sort310 && Vision309 && data308[42]==3 && !(Shots306 & (1<<Item))){
            Shots306|=1<<Item;
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("live309-%d.png"),Item),false,false);
        }
        if(!Vision309 && data308[1]>=5.5 && !(Shots306 & (1<<Item))){
            Shots306|=1<<Item;
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("rigid308-%d.png"),Item),false,false);
        }
    }
    if(!data308 && Time>3.85 && Time<4.2 && !(Shots306 & (1<<Item))){
        Shots306|=1<<Item;
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/(Physics307?FString::Printf(TEXT("grip307-%d.png"),Item):FString::Printf(TEXT("hands306-%d.png"),Item)),false,false);
    }
    double lateral310=0;
    if(Sort310 && data308){
        for(int j=0;j<10;++j)lateral310+=point308(12+3*j).Y*.1;
        for(int j=0;j<3;++j){
            const int base310=44+7*j;
            Objects[j]->SetWorldLocationAndRotation(point308(base310),FQuat(data308[base310+4],data308[base310+5],data308[base310+6],data308[base310+3]).GetNormalized());
        }
    }
    FVector base400=FVector::ZeroVector;
    if(Delivery400 && data308){
        for(int j=0;j<10;++j)lateral310+=point308(12+3*j).Y*.1;
        const double y400=100*data308[44];
        const double stride400=FMath::Clamp((y400-16*data308[46])/16.,0.,1.);
        const double dip400=FMath::Sin(UE_PI*stride400);
        base400=FVector(0,y400,-2.2*dip400);
        Crossing400->SetWorldLocation(FVector(100*data308[45],49,156));
        Parts[0]->SetWorldLocation(base400);
        Parts[1]->SetWorldLocation(base400);
        for(int j=0;j<2;++j){
            const double side400=j?1.:-1.;
            const double swing400=FMath::Clamp(2.*stride400-(j?0.:1.),0.,1.);
            const FVector hip400(0,11.7*side400,111),ankle400(0,11.7*side400,38);
            const FVector h400=hip400+base400;
            const FVector foot400=ankle400+FVector(0,16*(data308[46]+Ease(swing400)),5*FMath::Sin(UE_PI*swing400));
            const FVector leg400=foot400-h400;
            const double length400=leg400.Size();
            const double along400=(length400*length400-511.)/(2*length400);
            const FVector knee400=h400+leg400.GetSafeNormal()*along400+FVector::ForwardVector*FMath::Sqrt(FMath::Max(0.,1089.-along400*along400));
            const int first400=10+3*j;
            const FQuat thigh400=FQuat::FindBetweenNormals(FVector::DownVector,(knee400-h400).GetSafeNormal());
            const FQuat shin400=FQuat::FindBetweenNormals(FVector::DownVector,(foot400-knee400).GetSafeNormal());
            Parts[first400]->SetWorldLocationAndRotation(h400-thigh400.RotateVector(hip400),thigh400);
            Parts[first400+1]->SetWorldLocationAndRotation(knee400-shin400.RotateVector(hip400-FVector(0,0,33)),shin400);
            Parts[first400+2]->SetWorldLocation(foot400-ankle400);
        }
    }
    const FVector center(p.x,lateral310,p.z);
    for(int i=0;i<3;++i)Objects[i]->SetVisibility(Sort310 || i==Item);
    const double radius=50.*Objects[Item]->GetComponentScale().Y;
    if(Physics307 && !data308)Grip307.advance(Time,Item,radius);
    bool reached=!Grip307.failed;
    for(int h=0;h<2;++h){
        const int side=h*2-1;
        auto local=[&](double x,double y,double z){return center+FVector(x,side*y,z);};
        const double gap=radius+p.spread;
        const FVector desired=local(0,gap+3+.35*p.spread,Sort310?-.5:-3.);
        const FVector wrist=Arm(side,desired-base400,p.close)+base400+FVector(0,0,15);
        if(Delivery400){
            for(int j=0;j<2;++j)Parts[(h?7:2)+j]->AddWorldOffset(base400);
        }
        if(wrist.ContainsNaN() || FVector::Dist(wrist,desired+FVector(0,0,15))>.35)reached=false;
        auto link=[&](int n,FVector a,FVector b,double width,double depth){
            const FVector delta=b-a;
            auto* part=Hand306[h][n];
            part->SetWorldScale3D(FVector(width,depth,delta.Size()+.14)/100.);
            part->SetWorldLocationAndRotation((a+b)*.5,FQuat::FindBetweenNormals(FVector::UpVector,delta.GetSafeNormal()));
        };
        link(1,wrist,local(0,gap+3,9),3.6,3.6);
        link(0,local(0,gap+3,9),local(0,gap+2.5,5),7,2.6);
        for(int digit=0;digit<5;++digit){
            const bool thumb=digit==4;
            const double x=Hands306::fingerX(digit);
            const double z=thumb?2.3:-.7;
            const double edge=Hands306::surface(Item,radius,x,z);
            const FVector a=local(thumb?-3.:x,gap+2.5,thumb?7.:5.4);
            const FVector b=local(thumb?-4.:x,gap+2.3+.14*p.spread,thumb?5.:3.3);
            const FVector c=local(thumb?-3.6:x,gap+1.6+.35*p.spread,thumb?3.:1.);
            const FVector tip=data308?point308(12+3*(h*5+digit)):Physics307?local(x,.5+Grip307.pad[h*5+digit],z):local(x,edge+.5+1.65*p.spread,z-.23*p.spread);
            const int n=2+digit*3;
            if(data308){
                const FVector knuckle=FMath::Lerp(b,tip,.16);
                const FVector bend=FMath::Lerp(c,tip,.36);
                if(Vision309){
                    Pads309[h][digit*3]->SetWorldLocation(knuckle);
                    Pads309[h][digit*3+1]->SetWorldLocation(bend);
                    Pads309[h][digit*3+2]->SetWorldLocation(tip);
                }
                link(n,a,knuckle,1.25,1.25);
                link(n+1,knuckle,bend,1.12,1.12);
                link(n+2,bend,tip,1.15,1.15);
                continue;
            }
            link(n,a,b,1.15,1.15);
            link(n+1,b,c,1.05,1.05);
            link(n+2,c,tip,.95,.95);
        }
    }
    if(!reached){Paused=true;Locked=1;}
    else if(data308){
        Objects[Item]->SetWorldLocationAndRotation(point308(5),FQuat(data308[9],data308[10],data308[11],data308[8]).GetNormalized());
        Locked=0;
    }
    else {Objects[Item]->SetWorldLocation(Physics307?FVector(Grip307.x,0,Grip307.z):center);Locked=0;}
    if(player && LabCam){
        FVector eye=Sort310?FVector(103,-22,172):Physics307?FVector(102,-26,148):FVector(113,-64,156);
        FVector aim400(26,0,128);
        if(Delivery400){
            const bool wide400=data308 && (data308[42]==2 || data308[42]==3);
            const double blend400=FMath::Clamp(double(dt)*4.,0.,1.);
            const FVector target400=wide400?FVector(229,-84,160):FVector(121,base400.Y-48,161);
            eye=FMath::Lerp(LabCam->GetActorLocation(),target400,blend400);
            aim400=wide400?FVector(5,35,103):FVector(18,base400.Y,128);
        }
        LabCam->SetActorLocationAndRotation(eye,(aim400-eye).Rotation());
        if(player->GetViewTarget()!=LabCam)player->SetViewTarget(LabCam);
    }
    return;
 }

 if(!Trace26.IsEmpty()){Replay26(dt);return;}
 if(Unified){MissionStep(dt);return;}
 if(!CellToken.IsEmpty()){CellStep(dt);return;}
 if(!BalanceToken.IsEmpty()){BalanceStep(dt);return;}
 if(!Objects[2])return;
 auto* pc=GetWorld()->GetFirstPlayerController();
 const bool batch=FParse::Param(FCommandLine::Get(),TEXT("NovaQueue"));
 if(pc && !batch && !FParse::Param(FCommandLine::Get(),TEXT("NovaVerify"))){
  if(pc->WasInputKeyJustPressed(EKeys::SpaceBar))Paused=!Paused;
  if(!Mission && pc->WasInputKeyJustPressed(EKeys::R))ResetTask();
  if(pc->WasInputKeyJustPressed(EKeys::One))Pending=0;
  if(pc->WasInputKeyJustPressed(EKeys::Two))Pending=1;
  if(pc->WasInputKeyJustPressed(EKeys::Three))Pending=2;
  if(pc->WasInputKeyJustPressed(EKeys::F)){Pending=1;FaultNext=true;}
 }

 if(!pc)return;
 const bool suite=FParse::Param(FCommandLine::Get(),TEXT("NovaVerify"));
 if(!Started){
    Started=true;
    int32 request=1;
    FParse::Value(FCommandLine::Get(),TEXT("NovaFetch="),request);
    if(request<0||request>2){Mission=6;return;}
    if(batch){
        FParse::Value(FCommandLine::Get(),TEXT("NovaItems="),Items);
        bool valid=!suite && !FParse::Param(FCommandLine::Get(),TEXT("LabVerify")) && Items.Len()>0 && Items.Len()<=3;
        for(TCHAR digit:Items)valid &= digit>='0' && digit<='2';
        if(!valid){Mission=6;UE_LOG(LogTemp,Warning,TEXT("LAB17 INVALID"));FPlatformMisc::RequestExit(false);return;}
        request=Items[0]-'0';
        Drops=FParse::Param(FCommandLine::Get(),TEXT("DropFrame"))?1:0;
        if(FParse::Param(FCommandLine::Get(),TEXT("DeadSensor")))Drops=3;
        UE_LOG(LogTemp,Display,TEXT("LAB17 BEGIN %s"),*Items);
    }
    Requested=request;
    if(batch){
        NovaAnkle::State forecast;
        if(FParse::Param(FCommandLine::Get(),TEXT("BalanceFault")))forecast.q=.5;
        while(forecast.tick<200 && forecast.advance()){}
        if(forecast.tick!=200 || !forecast.settled()){
            UE_LOG(LogTemp,Warning,TEXT("ROBOFIX unstable ankle forecast"));
            Mission=6;return;
        }
        UE_LOG(LogTemp,Display,TEXT("PPO STABLE ticks=%d pitch=%.6f speed=%.6f"),forecast.tick,forecast.q,forecast.v);
    }
    MovingGate=FParse::Param(FCommandLine::Get(),TEXT("MovingGate"));
    Shuffle=FParse::Param(FCommandLine::Get(),TEXT("Shuffle"));
    if(batch && FParse::Param(FCommandLine::Get(),TEXT("ReverseSlots")))RotationSlots=2;
    if(Shuffle)for(int j=0;j<3;j++)Objects[j]->SetWorldLocation(Station((j+RotationSlots)%3,false));
 }
 bool mirror=pc->WasInputKeyJustPressed(EKeys::M);
 bool blocked=pc->WasInputKeyJustPressed(EKeys::B);
 bool fetch=pc->WasInputKeyJustPressed(EKeys::G)||(Mission && pc->WasInputKeyJustPressed(EKeys::R));
 if(FParse::Param(FCommandLine::Get(),TEXT("LabVerify"))){
 if(Verify==0){blocked=true;Verify=1;}
 else if(Verify==1 && Mission==6){mirror=true;Verify=2;}
 else if(Verify==2 && Mission==5){fetch=true;Verify=3;}
 }
 if(suite){
    mirror=false;fetch=false;blocked=false;
    if(SuiteStep==4 && Mission==5){FPlatformMisc::RequestExit(false);return;}
    if(SuiteStep==0){blocked=true;SuiteStep=1;}
    else if(SuiteStep==1 && Mission==6){fetch=true;Requested=0;MovingGate=true;Shuffle=true;SuiteStep=2;}
    else if(SuiteStep==2 && Mission==5){mirror=true;Requested=2;MovingGate=false;SuiteStep=3;}
    else if(SuiteStep==3 && Mission==5){fetch=true;Requested=1;SuiteStep=4;}
 }
 if(batch){
    mirror=blocked=fetch=false;
    if(Mission==5){
        const double miss=FVector::Dist(Objects[Requested]->GetComponentLocation(),FVector(-168,Requested==2?0:Gripper*19,135));
        if(!FMath::IsFinite(miss)||miss>=.5){Mission=6;}
        else{
            UE_LOG(LogTemp,Display,TEXT("LAB17 DONE %d %d"),BatchIndex,Requested);
            BatchIndex++;
            if(BatchIndex>=Items.Len()){
                UE_LOG(LogTemp,Display,TEXT("LAB17 COMPLETE"));
                Mission=7; FPlatformMisc::RequestExit(false);return;
            }
            Requested=Items[BatchIndex]-'0';
            Retries=0;fetch=true;
        }
    }
    if(Mission==6 || (Waiting && (HoldSeconds+=dt)>8.)){
        UE_LOG(LogTemp,Warning,TEXT("LAB17 STOP %d"),BatchIndex);
        Mission=7;FPlatformMisc::RequestExit(false);return;
    }
    if(!Waiting)HoldSeconds=0;
    if(Mission==7)return;
 }
 if(mirror||blocked||fetch){
 for(int r=0;r<7;r++)Pads[r]->SetWorldLocation(FVector((r-6)*32+6,0,10.5));
 for(auto* part:Parts)part->SetWorldLocationAndRotation(FVector::ZeroVector,FQuat::Identity);
 if(LabCam && !ViewPos.IsNearlyZero())LabCam->SetActorLocationAndRotation(ViewPos,ViewRot);
 Barrier->SetWorldLocation(FVector(-96,blocked?0:mirror?-15:15,43));
 ResetTask();
 if(Shuffle)for(int j=0;j<3;j++)Objects[j]->SetWorldLocation(Station((j+RotationSlots)%3,false));
 GateTime=0;Checking=0;Waiting=false; GateSide=mirror?-15.:15.;
 Mission=1;WalkTime=0;Walking=true;ScanTime=0;Profile=0;Route=0;Recording=false;Cursor=0;
 }
 int chosen=pc->WasInputKeyJustPressed(EKeys::Four)?0:pc->WasInputKeyJustPressed(EKeys::Five)?1:pc->WasInputKeyJustPressed(EKeys::Six)?2:-1;
 if(suite||batch)chosen=-1;
 if(chosen>=0){Waiting=false;Mission=0;Route=0;Barrier->SetWorldLocation(FVector(-96,80,43));
 ResetTask();Walking=true;WalkTime=0;Profile=chosen;Cursor=0;Recording=false;Paused=false;
 for(int r=0;r<7;r++)Pads[r]->SetWorldLocation(FVector((r-6)*32+6,0,10.5+NovaGait::pad(r,Profile)));
 }
 if(Paused)return;
 if(Mission==1){
 ScanTime+=dt;
 if(ScanTime<1.5)return;
 bool dropped=batch && Drops>0;
 if(dropped){Drops--;UE_LOG(LogTemp,Display,TEXT("LAB17 DROPPED"));}
 if(dropped||!Scan()){
    UE_LOG(LogTemp,Warning,TEXT("ROBOFIX %s"),dropped?TEXT("frame lost"):TEXT("depth or route rejected"));
    if(batch && Retries<2){
        ++Retries;
        UE_LOG(LogTemp,Display,TEXT("LAB17 RETRY %d"),Retries);
        ScanTime=0;return;
    }
    UE_LOG(LogTemp,Warning,TEXT("LAB11 BLOCK"));Mission=6;return;
 }
 if(batch && Retries)UE_LOG(LogTemp,Display,TEXT("LAB17 RECOVERED"));
 if(FParse::Param(FCommandLine::Get(),TEXT("NovaVision"))){
    Mission=8;
    ScanTime=0;
    return;
 }
 Mission=2;
 }
 if(Mission==8){
    ScanTime+=dt;
    FString reply;
    if(!FFileHelper::LoadFileToString(reply,*(FPaths::ProjectDir()/FString::Printf(TEXT("Reports/vlm%d.reply"),BatchIndex)))){
        if(ScanTime<120)return;
    }
    FString nonce;
    FParse::Value(FCommandLine::Get(),TEXT("VisionKey="),nonce);
    const int32 slot=FMath::RoundToInt(Target.Y/14.)+1;
    if(nonce.IsEmpty() || reply!=FString::Printf(TEXT("%s-%d-%d-%d"),*nonce,BatchIndex,Requested,slot) || !Scan(true)){
        Mission=6;
        UE_LOG(LogTemp,Warning,TEXT("LAB20 BLOCK"));
        return;
    }
    UE_LOG(LogTemp,Display,TEXT("LAB20 AGREEMENT slot=%d"),slot);
    Mission=2;
 }
 if(Mission==6||Mission==5)return;
 if(Mission==2||Mission==4){
    if(MovingGate && Mission==2 && WalkTime>=2.){
        GateTime+=FMath::Min(dt,.06f);
        double y=GateSide*(1.-Ease(GateTime/.45)+Ease((GateTime-2.)/.45));
        Barrier->SetWorldLocation(FVector(-96,y,43));
    }
    Checking-=dt;
    if(Checking<=0){
        Checking=.20;
        bool clear=Scan(true);
        // Known gate trajectory. Sample the next 400 ms in simulation time.
        if(clear && MovingGate && Mission==2 && WalkTime>=2.){
            for(int j=1;j<=20;++j){
                double t=GateTime+.02*j-FMath::Max(0.,2.-WalkTime);
                double predicted=GateSide*(1.-Ease(t/.45)+Ease((t-2.)/.45));
                if(FMath::Abs(Route-predicted)<34){
                    if(!Waiting)UE_LOG(LogTemp,Display,TEXT("AEGIS HOLD horizon=%.2f"),.02*j);
                    clear=false;break;
                }
            }
        }
        if((Waiting && clear)||(!Waiting && !clear)){
            UE_LOG(LogTemp,Display,TEXT("LAB16 %s at %.3f"),clear?TEXT("RESUME"):TEXT("HOLD"),WalkTime);
        }
        Waiting=!clear;
    }
    if(Waiting)return;
 }
 if(Mission==3){
 Time+=FMath::Min(dt,.06f);
 if(Time<2.9){
    Checking-=dt;
    if(Checking<=0){Checking=.20;if(!Scan(true)){Mission=6;UE_LOG(LogTemp,Warning,TEXT("LAB16 GRASP ABORT"));return;}}
 }
 FVector carry(24,Requested==2?0:Gripper*19,135),high=Target+FVector(0,0,15);
 FVector goal=FMath::Lerp(FVector(0,Gripper*30,89),high,Ease(Time/1.6));
 if(Time>=1.6)goal=FMath::Lerp(high,Target,Ease((Time-1.6)/.9));
 if(Time>=2.9)goal=FMath::Lerp(Target,high,Ease((Time-2.9)/1.));
 if(Time>=3.9)goal=FMath::Lerp(high,carry,Ease((Time-3.9)/1.2));
 // The support hand approaches only after the sphere clears the table.
 const double join=Requested==2?Ease((Time-3.9)/1.2):0.;
 const FVector contact(0,Gripper*4.,0);
 FVector hand=Arm(Gripper,goal+contact*join,Ease((Time-2.5)/.4))-contact*join;
 if(Requested==2){
    const FVector rest(0,-Gripper*30.4,89);
    const FVector ready(24,-Gripper*17,135);
    FVector support=FMath::Lerp(rest,ready,Ease((Time-2.9)/1.4));
    support=FMath::Lerp(support,carry-contact,Ease((Time-4.3)/.8));
    const FVector other=Arm(-Gripper,support,join);
    if(Time>=5.1){
        if(other.ContainsNaN() || FVector::Dist(other,carry-contact)>.4){
            Mission=6; UE_LOG(LogTemp,Warning,TEXT("DUAL BLOCK support")); return;
        }
        if(Time>=5.2)UE_LOG(LogTemp,Display,TEXT("DUAL CONTACT side=%d gap=%.3f"),Gripper,FVector::Dist(hand+contact,other));
    }
 }
 if(Time>=2.9){
 if(FVector::Dist(hand,goal)>.4){Mission=6;UE_LOG(LogTemp,Warning,TEXT("LAB11 BLOCK grip"));return;}
 Objects[Requested]->SetWorldLocation(hand);}
 if(Time>=5.2){FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports/grasp.png"),true,false);Mission=4;Walking=true;WalkTime=8.6;UE_LOG(LogTemp,Display,TEXT("LAB11 GRASP"));}
 return;
 }
 if(Walking){
 if(LabCam && WalkTime==0 && ViewPos.IsNearlyZero()){ViewPos=LabCam->GetActorLocation();ViewRot=LabCam->GetActorQuat();}
 Walk(FMath::Min(dt,.06f));return;
 }
 FString file=FPaths::ProjectSavedDir()/TEXT("NovaDemo.txt");
 if(pc->WasInputKeyJustPressed(EKeys::D)){
 Recording=!Recording;Cursor=0;
 if(Recording)Demo.Reset();
 else {FString ids;for(int id:Demo)ids+=FString::FromInt(id);FFileHelper::SaveStringToFile(ids,*file);}
 UE_LOG(LogTemp,Display,TEXT("NOVA recording %d"),int(Recording));
 }
 if(pc->WasInputKeyJustPressed(EKeys::P)){
 FString ids;
 if(FFileHelper::LoadFileToString(ids,*file)){
 Demo.Reset();Recording=false;Cursor=0;
 for(int z=0;z<ids.Len() && z<64;z++)if(ids[z]>='0' && ids[z]<='2')Demo.Add(ids[z]-'0');
 if(Demo.Num())Pending=Demo[Cursor++];
 }}
 FString request=FPaths::ProjectSavedDir()/TEXT("NovaRequest.txt");
 if(pc->WasInputKeyJustPressed(EKeys::V)){
 FString cmd;FFileHelper::LoadFileToString(cmd,*request);cmd=cmd.TrimStartAndEnd().ToLower();
 int id=cmd==TEXT("move cube")?0:cmd==TEXT("move bottle")?1:cmd==TEXT("move sphere")?2:-1;
 FVector2D pixel;int sx=0,sy=0;pc->GetViewportSize(sx,sy);
 if(id>=0 && Objects[id] && Objects[id]->IsVisible() && pc->ProjectWorldLocationToScreen(Objects[id]->GetComponentLocation(),pixel) && pixel.X>=0 && pixel.Y>=0 && pixel.X<sx && pixel.Y<sy){
 Pending=id;UE_LOG(LogTemp,Display,TEXT("NOVA queued %d"),id);
 }else UE_LOG(LogTemp,Warning,TEXT("NOVA request rejected"));
 }

 double step=FMath::Min(dt,.06f);Time+=step;Clock+=step;
 if(Fault && !Locked && Time>=.60){
  Locked=Active;Frozen=FMath::Lerp(Home(Active),Start+FVector(0,0,13),Ease(.60/1.6));
  Active=-Active;Time=0;
  UE_LOG(LogTemp,Display,TEXT("V04 FAULT locked=%d takeover=%d drift=%.4f"),Locked,Active,FVector::Dist(Start,Objects[Item]->GetComponentLocation()));
 }
 double t=Time-(Locked?.85:0.);
 FVector above=FVector(0,0,13);
 FVector idle=Home(-Active);
 if(Locked)idle=FMath::Lerp(Frozen,idle,Ease((t-6.7)/1.0));
 Arm(-Active,idle,0);
 FVector pos=FMath::Lerp(Home(Active),Start+above,Ease(t/1.6));
 if(t>=1.6)pos=Start+above*(1-Ease((t-1.6)/.85));
 if(t>=2.8)pos=Start+above*Ease((t-2.8)/.95);
 if(t>=3.75)pos=FMath::Lerp(Start,End,Ease((t-3.75)/1.35))+above;
 if(t>=5.1)pos=End+above*(1-Ease((t-5.1)/.9));
 if(t>=6.3)pos=End+above*Ease((t-6.3)/.7);
 if(t>=7)pos=FMath::Lerp(End+above,Home(Active),Ease((t-7)/1.15));
 FVector tip=Arm(Active,pos,Ease((t-2.45)/.35)-Ease((t-6)/.30));
 Error=FVector::Dist(tip,pos);MaxError=FMath::Max(Error,MaxError);
 if(t>=2.8 && t<6.3)Objects[Item]->SetWorldLocation(tip);
 auto look=pos-FVector(0,0,165);
 FQuat head=Yaw(FMath::Clamp(look.Rotation().Yaw*.63,-40.,40.))*Pitch(-19+2*FMath::Sin(Clock*2));
 FVector neck(0,0,165);Parts[1]->SetWorldLocationAndRotation(neck-head.RotateVector(neck),head);
 Phase=t<0?0:t<1.6?1:t<2.45?2:t<2.8?3:t<3.75?4:t<5.1?5:t<6.3?6:7;
 if(t>=8.25){
  double miss=FVector::Dist(Objects[Item]->GetComponentLocation(),End);
  bool ok=miss<.2 && MaxError<.2;
  UE_LOG(LogTemp,Display,TEXT("V04 RESULT job=%d item=%d side=%d takeover=%d miss_cm=%.4f max_ik_cm=%.4f ok=%d"),Job,Item,Active,int(Locked!=0),miss,MaxError,int(ok));
  if(!ok){Paused=true;Phase=8;return;}

 if(Recording && Demo.Num()<64)Demo.Add(Item);
 if(!Recording && Cursor>0 && Cursor<Demo.Num())Pending=Demo[Cursor++];
 UE_LOG(LogTemp,Display,TEXT("NOVA completed item %d"),Item);
 Done++;Job++;AtGoal[Item]=!AtGoal[Item];Plan();
 }
}
void ANovaHUD::DrawHUD(){
 Super::DrawHUD();
 auto* m=GetWorld()->GetAuthGameMode<ANovaTask>();if(!m||!Canvas)return;
 if(m->Hand306[0][0]){
    const TCHAR* shape=m->Item==0?TEXT("CUBE"):m->Item==1?TEXT("CYLINDER"):TEXT("SPHERE");
    if(m->Delivery400){
        const double* frame=m->Rigid308.GetData();
        static const TCHAR* phases400[]={TEXT("LOCATE"),TEXT("LIFT"),TEXT("CHECK CROSSING"),TEXT("CARRY"),TEXT("DELIVER"),TEXT("RECOVER")};
        const TCHAR* stage400=m->Locked?TEXT("REACH LIMIT"):m->Paused?TEXT("PAUSED"):(!frame || m->Delay309>2)?TEXT("WAITING"):phases400[int(frame[42])];
        DrawText(FString::Printf(TEXT("NOVA  /  SIMULATION    %s    %s"),shape,stage400),FLinearColor::White,36,30);
        if(frame)DrawText(FString::Printf(TEXT("%.0f / 4 strides    %.0f pads    %.0f mm clearance    %.0f retries"),frame[46],frame[2],frame[47]*1000,frame[3]),FLinearColor::White,36,55);
        DrawText(TEXT("Space pause    R reset    P push    G release on carry"),FLinearColor::White,36,80);
        return;
    }
    if(m->Sort310){
        const double* row=m->Rigid308.GetData();
        static const TCHAR* labels310[]={TEXT("TRACK"),TEXT("GRASP"),TEXT("LIFT"),TEXT("SORT"),TEXT("PLACE"),TEXT("RETRACT")};
        const TCHAR* state=m->Locked?TEXT("REACH LIMIT"):m->Paused?TEXT("PAUSED"):(!row || m->Delay309>2)?TEXT("WAITING"):labels310[int(row[42])];
        DrawText(FString::Printf(TEXT("NOVA 3.1.0   %s   %s"),shape,state),FLinearColor::White,36,30);
        if(row)DrawText(FString::Printf(TEXT("Object %.0f / 3     Contacts %.0f     Scans %.0f"),row[3]+1,row[2],row[43]),FLinearColor::White,36,54);
        DrawText(TEXT("Space pause    R restart    P push    G release"),FLinearColor::White,36,78);
        return;
    }
    if(m->Vision309){
        const double* row=m->Rigid308.GetData();
        static const TCHAR* stages309[]={TEXT("CAMERA SCAN"),TEXT("CLOSE"),TEXT("LIFT"),TEXT("TRANSFER"),TEXT("PLACE"),TEXT("RETRY")};
        const TCHAR* state=m->Locked?TEXT("REACH LIMIT"):m->Paused?TEXT("PAUSED"):(!row || m->Delay309>2)?TEXT("WAITING"):stages309[int(row[42])];
        DrawText(FString::Printf(TEXT("NOVA 3.0.9   %s   %s"),shape,state),FLinearColor::White,36,30);
        if(row)DrawText(FString::Printf(TEXT("Frame %d    RGB scans %.0f    Contacts %.0f    Retries %.0f    %s"),m->Sequence309,row[43],row[2],row[3],row[4]?TEXT("RECOVERED"):TEXT("")),FLinearColor::White,36,54);
        DrawText(TEXT("P push    G release during lift or transfer    Space pause    R restart"),FLinearColor::White,36,78);
        return;
    }
    if(!m->Rigid308.IsEmpty()){
        const double* row=m->Rigid308.GetData()+m->Row308*42;
        const TCHAR* state=m->Locked?TEXT("REACH LIMIT"):m->Paused?TEXT("PAUSED"):row[1]>7.5?TEXT("RELEASE"):row[4]?TEXT("RECOVERED"):row[3]?TEXT("REGRASP"):row[1]>2.3?TEXT("DROP"):TEXT("LIFT");
        DrawText(FString::Printf(TEXT("NOVA 3.0.8   %s   %s"),shape,state),FLinearColor::White,36,30);
        DrawText(FString::Printf(TEXT("MuJoCo replay   %d pads   %.2f s"),int(row[2]),row[1]),FLinearColor::White,36,56);
        return;
    }
    if(m->Physics307){
        const auto& grip=m->Grip307;
        DrawText(FString::Printf(TEXT("NOVA 3.0.7   %s   %s"),shape,m->Locked?TEXT("STOP"):m->Paused?TEXT("PAUSED"):grip.boost?TEXT("SLIP RESPONSE"):TEXT("PINCH")),FLinearColor::White,36,30);
        DrawText(FString::Printf(TEXT("%d contacts   %.1f N   peak slip %.2f mm"),grip.contacts,grip.force,10*grip.peak),FLinearColor::White,36,54);
        DrawText(TEXT("Space pause    R restart"),FLinearColor::White,36,78);
        return;
    }
    DrawText(FString::Printf(TEXT("NOVA 3.0.6   /   %s   /   %s"),shape,m->Locked?TEXT("REACH LIMIT"):m->Paused?TEXT("PAUSED"):TEXT("KINEMATIC")),FLinearColor::White,36,30);
    DrawText(TEXT("Space pause    R restart"),FLinearColor::White,36,56);
    return;
 }
 if(!m->Trace26.IsEmpty()){
    const double* d=m->Trace26.GetData()+104*m->Frame26;
    const bool recovery=d[4]>=4;
    const bool mission29=d[4]>=20;
    const bool resume=d[4]>=9 && !mission29;
    const bool fail=d[5]<0 || d[4]<2 || d[5]==2;
    const FLinearColor accent=fail?FLinearColor(1,.36,.1):FLinearColor(.1,.95,.78);
    const TCHAR* label=d[5]<0?TEXT("BALANCE / ROUTE FAILED"):d[4]<2?TEXT("GRIP LOST"):d[1]>200?(d[5]>0?TEXT("ARRIVED"):TEXT("CARRY")):d[2]>0?TEXT("PUSH"):d[1]>50?TEXT("RECOVER"):TEXT("GRIP");
    if(recovery){
        label=d[5]<0?TEXT("FALL"):d[5]==2?TEXT("HELD ONLY"):d[5]==1?TEXT("RECOVERED"):
            d[4]<7?(d[3]>60?TEXT("FLOOR RECOVERY"):TEXT("STAND AND SETTLE")):
            d[2]>0?TEXT("EXTERNAL PUSH"):d[1]<50?TEXT("READY"):TEXT("CORRECT AND SETTLE");
    }
    if(resume){
        static const TCHAR* stages[]={TEXT("REACH 1"),TEXT("REACH 2"),TEXT("PUSH"),TEXT("TASK PAUSED"),TEXT("GET UP"),TEXT("RESUME REACH 2"),TEXT("REACH 3")};
        label=d[5]==1?TEXT("TASK COMPLETE"):stages[FMath::Clamp(int(d[4])-9,0,6)];
    }
    if(mission29){
        static const TCHAR* names[]={TEXT("LOCATE RED CUBE"),TEXT("APPROACH"),TEXT("SCAN TABLE"),TEXT("PICK UP"),TEXT("PUSH + GRIP LOSS"),TEXT("STABILISE"),TEXT("LOCATE DROPPED CUBE"),TEXT("REGRASP"),TEXT("MOVE TO BLUE PAD"),TEXT("VERIFY"),TEXT("PLACEMENT VERIFIED")};
        label=names[FMath::Clamp(int(d[4])-20,0,10)];
    }
    DrawRect(FLinearColor(.01,.02,.04,.93),20,20,340,123);
    DrawRect(accent,20,20,4,123);
    if(m->Sorting302){
        label=d[5]<0?TEXT("STOPPED / CHECK LOG"):d[4]==30?TEXT("BOTH VERIFIED"):
              d[4]==23?TEXT("GRASP RED"):d[4]==27?TEXT("GRASP GREEN"):
              d[4]==28?TEXT("RED TO BLUE"):d[4]==24?TEXT("GREEN TO VIOLET"):
              d[4]==25?TEXT("WAIT FOR CLEARANCE"):TEXT("APPROACH");
        if(!m->Order303.IsEmpty()){
            DrawText(FString::Printf(TEXT("%s  /  %s  /  %s"),m->Demo304?TEXT("3.0.4"):TEXT("3.0.3"),*m->Order303,m->Freeze26?TEXT("PAUSED"):TEXT("LIVE")),accent,36,30);
        }else DrawText(m->Freeze26?TEXT("NOVA 3.0.2   /   PAUSED"):TEXT("NOVA 3.0.2   /   LIVE SORT"),accent,36,30);
    }else if(m->Live40){
        if(d[5]<0)label=TEXT("STOPPED / CHECK LOG");
        else if(d[4]==31)label=TEXT("FALL TEST / 190 N");
        else if(d[4]==32)label=TEXT("FLOOR RECOVERY");
        else if(d[4]==33)label=TEXT("CHECK BALANCE");
        else if(d[4]==24)label=TEXT("LOAD TEST");
        DrawText(FString::Printf(TEXT("NOVA SIM   /   %s   /   %d N   /   %s"),
            m->Freeze26?TEXT("PAUSED"):m->Wait40>2?TEXT("WAITING"):TEXT("LIVE"),
            m->Push40,m->Drop40?TEXT("DROP ON"):TEXT("DROP OFF")),accent,36,30);
    }else DrawText(FString::Printf(TEXT("NOVA %s    /    REPLAY    /    %s"),mission29?TEXT("2.9"):resume?TEXT("2.8"):recovery?TEXT("2.7"):TEXT("2.6"),m->Freeze26?TEXT("PAUSED"):m->Slow26?TEXT("0.25x"):TEXT("0.5x")),accent,36,30);
    DrawText(label,FLinearColor::White,36,50,nullptr,1.25);
    DrawText(FString::Printf(TEXT("Trial %.0f    Frame %.0f    Tilt %.1f deg"),d[0],d[1],d[3]),FLinearColor::White,36,78);
    if(recovery){
        const TCHAR* task=m->Demo304?(m->Source304==TEXT("human")?TEXT("Taught"):TEXT("Example")):m->Sorting302?TEXT("Two cubes"):mission29?TEXT("Red to blue"):resume?TEXT("Arm task"):d[4]==4?TEXT("Side B"):d[4]==5?TEXT("Face down"):d[4]==6?TEXT("Side A"):d[4]==7?TEXT("Unloaded"):TEXT("Torso load");
        DrawText(FString::Printf(TEXT("%s   /   %.1f N   /   Hip %.1f cm"),task,d[2],100*d[8]),accent,36,96);
    }else DrawText(FString::Printf(TEXT("%.1f N    Jaw contacts %.0f / 2"),d[2],d[4]),accent,36,96);
    if(m->Demo304){
        DrawText(TEXT("T teach    Space pause    R restart"),FLinearColor::White,36,116);
        if(m->Teaching304){
            DrawRect(FLinearColor(.01,.02,.04,.98),20,148,340,325);
            DrawText(TEXT("TEACH   /   T cancels"),accent,36,160);
            if(m->First304<0){
                DrawText(TEXT("Choose the first cube"),FLinearColor::White,36,200);
                DrawText(TEXT("1   Red first       2   Green first"),accent,36,230);
            }else{
                const bool green=(m->First304^m->Stroke304)!=0;
                DrawText(green?TEXT("Green to violet"):TEXT("Red to blue"),FLinearColor::White,36,187);
                DrawText(TEXT("Tap arrows to draw. Enter at the pad."),accent,36,210);
                for(int i=-4;i<=4;i++)for(int j=0;j<=10;j++)
                    DrawRect(FLinearColor(.2,.3,.4),188+i*28,246+j*19,3,3);
                DrawRect(green?FLinearColor(.6,.1,1):FLinearColor(.05,.25,1),177,424,25,25);
                for(int i=1;i<m->Path304.Num();i++){
                    auto a=m->Path304[i-1],b=m->Path304[i];
                    DrawLine(189+28*a.X,247+19*a.Y,189+28*b.X,247+19*b.Y,accent,3);
                }
                DrawRect(green?FLinearColor(.05,1,.2):FLinearColor(1,.05,.04),
                    181+28*m->Cursor304.X,239+19*m->Cursor304.Y,16,16);
            }
        }
    }else DrawText(m->Sorting302?TEXT("Space pause    R restart"):m->Live40?TEXT("Space pause   P force   G grip fault   R reset"):TEXT("Space pause    Arrows step    S slow    R restart"),FLinearColor::White,36,116);
    DrawRect(accent,20,143,340.f*(m->Frame26+1)/(m->Trace26.Num()/104),3);
    return;
 }
 if(m->Unified){
    const TCHAR* stageNames[]={TEXT("01    STABILISE"),TEXT("02    WALK"),TEXT("03    SORT"),TEXT("STOPPED")};
    const bool warning=m->Waiting || m->Stage20==3 || m->BalanceResult<0;
    const FLinearColor accent=warning?FLinearColor(1,.4,.1):FLinearColor(.12,.93,.78);
    DrawRect(FLinearColor(.006,.015,.026,.95),24,24,357,126);
    DrawRect(accent,24,24,4,126);
    DrawText(m->Adaptive22?TEXT("NOVA-1   /   V2.2   RECOVERY"):m->Learned21?TEXT("NOVA-1   /   V2.1   LEARNED GAIT"):TEXT("NOVA-1    /    V2.0     +     MISSION"),accent,43,36,nullptr,1.15);
    DrawText(stageNames[m->Stage20],FLinearColor::White,43,62,nullptr,1.35);
    FString detail=m->CellLabel;
    if(m->Stage20==0)detail=FString::Printf(TEXT("Tilt %.2f deg    Push %.1f N"),m->TiltDeg,m->PushN);
    if(m->Stage20==1)detail=m->Waiting?TEXT("AEGIS   /   HOLD"):TEXT("DEPTH   /   CLEAR");
    if(m->Learned21 && m->Stage20==1 && !m->Waiting)detail=FString::Printf(TEXT("GAIT   /   %.2f m"),m->WalkTime);
    if(m->Adaptive22 && m->Stage20==1 && !m->Waiting){
        if(m->Force22>0.)detail=FString::Printf(TEXT("PUSH   /   %.1f N"),m->Force22);
        else if(m->Correcting22)detail=FString::Printf(TEXT("ADAPTING   /   %.2f m"),m->WalkTime);
    }
    DrawText(detail,accent,43,91,nullptr,1.1);
    DrawText(FString::Printf(TEXT("Balance %d/200    RGB scans %d"),m->BalanceTick,m->CellScan),FLinearColor::White,43,118);
    return;
 }
 if(!m->CellToken.IsEmpty()){
    DrawRect(FLinearColor(.006,.017,.032,.94),22,22,360,103);
    DrawText(TEXT("NOVA 1.19   /   RGB WORKCELL"),FLinearColor(.1,.94,.78),38,35,nullptr,1.15);
    DrawText(m->CellLabel,FLinearColor::White,38,65,nullptr,1.25);
    DrawText(FString::Printf(TEXT("Camera scans %d   /   Step %d"),m->CellScan,m->CellFrame),FLinearColor::White,38,96);
    return;
 }
 if(!m->BalanceToken.IsEmpty()){
    const FLinearColor accent=m->BalanceResult<0?FLinearColor(1,.3,.1):FLinearColor(.1,.95,.78);
    DrawRect(FLinearColor(.01,.02,.04,.93),24,24,365,134);
    DrawRect(accent,24,24,4,134);
    const bool body24=FParse::Param(FCommandLine::Get(),TEXT("Body24"));
    const bool cross25=FParse::Param(FCommandLine::Get(),TEXT("Cross25"));
    DrawText(cross25?TEXT("NOVA 2.5   /   LOADED CROSSING"):body24?TEXT("NOVA 2.4   /   WHOLE BODY"):FParse::Param(FCommandLine::Get(),TEXT("Stance23"))?TEXT("NOVA 2.3   /   LATERAL RECOVERY"):m->Brace?TEXT("NOVA 1.19   /   WIDE   /   PPO + PD"):TEXT("NOVA 1.16   /   PPO + PD   /   LIVE"),accent,42,37,nullptr,1.2);
    const TCHAR* state=m->BalanceResult<0?TEXT("FAILED"):m->BalanceResult==1?TEXT("RECOVERED"):m->BalanceResult==2?TEXT("HELD ONLY"):m->BalanceTick==0?TEXT("CONNECTING"):m->PushN>0?TEXT("PUSH"):m->BalanceTick<=50?TEXT("STANDING"):TEXT("STABILISING");
    if(body24 && m->BalanceResult>=0 && m->BalanceTick>=200)state=m->BalanceResult==1?TEXT("ARRIVED"):TEXT("WALKING");
    if(cross25 && m->CrossHold && m->BalanceResult==0)state=TEXT("YIELDING");
    DrawText(FString::Printf(TEXT("%s    %.2f s"),state,m->BalanceTick*.02),FLinearColor::White,42,66,nullptr,1.4);
    DrawText(FString::Printf(TEXT("Tilt %.2f deg    %s %.2f cm"),m->TiltDeg,body24 && m->BalanceTick>200?TEXT("Travel"):TEXT("Drift"),m->DriftCm),FLinearColor::White,42,98);
    DrawText(FString::Printf(TEXT("External push %.1f N"),m->PushN),accent,42,120);
    return;
 }
 if(m->Mission||m->Walking){
 const TCHAR* states[]={TEXT("GAIT TEST"),TEXT("DEPTH SCAN"),TEXT("APPROACH"),TEXT("GRASP"),TEXT("RETURN"),TEXT("ITEM READY"),TEXT("PATH BLOCKED"),TEXT("SESSION END"),TEXT("VISION CHECK")};
 FLinearColor ink=m->Mission==6?FLinearColor(1,.27,.08):FLinearColor(.09,.9,.76);
 DrawRect(FLinearColor(.006,.013,.022,.92),24,24,283,108);
 DrawRect(ink,24,24,3,108);
 const TCHAR* shape[]={TEXT("CUBE"),TEXT("BOTTLE"),TEXT("SPHERE")};
 DrawText(FString::Printf(TEXT("NOVA  1.15    /    %s"),shape[m->Requested]),ink,43,38,nullptr,1.15);
 DrawText(m->Waiting && m->Mission!=0?TEXT("SAFETY HOLD"):(m->Requested==2 && m->Mission==4?TEXT("TWO-HAND RETURN"):states[m->Mission]),FLinearColor::White,43,65,nullptr,1.42);
 DrawText(FString::Printf(TEXT("Route offset   %+.0f cm"),m->Route),FLinearColor::White,43,101);
 DrawRect(FLinearColor(.006,.013,.022,.92),24,Canvas->SizeY-59,650,37);
 DrawText(!m->Items.IsEmpty()?FString::Printf(TEXT("NOVA 1.9   /   Fetch %d of %d    |    Esc closes the simulation"),FMath::Min(m->BatchIndex+1,m->Items.Len()),m->Items.Len()):FParse::Param(FCommandLine::Get(),TEXT("NovaVerify"))?TEXT("Automated test   /   Keyboard controls disabled   /   Esc to close"):TEXT("G   Fetch      M   Mirror obstacle      B   Block route      4-6   Gait tests      Space   Pause"),FLinearColor::White,40,Canvas->SizeY-49);
 return;}
 const TCHAR* names[]={TEXT("Amber cube"),TEXT("Red bottle"),TEXT("White sphere")};
 const TCHAR* phases[]={TEXT("FAULT DETECTED"),TEXT("APPROACH"),TEXT("ALIGN"),TEXT("GRIP"),TEXT("LIFT"),TEXT("TRANSFER"),TEXT("PLACE"),TEXT("RETURN"),TEXT("TARGET MISSED")};
 FLinearColor accent=m->Locked?FLinearColor(1,.45,.08):FLinearColor(.06,.91,.82),white(.92,.96,1),muted(.58,.7,.78);
 auto label=[&](FString s,float x,float y,FLinearColor col,float scale=1.f){DrawText(s,col,x,y,GEngine->GetMediumFont(),scale);};
 DrawRect(FLinearColor(.006,.014,.022,.91),24,26,257,245);
 DrawRect(accent,24,26,3,245);
 label(TEXT("NOVA-1    /    DUAL ARM"),40,42,muted);
 label(m->Paused && m->Phase!=8?TEXT("PAUSED"):phases[m->Phase],40,72,accent,1.28);
 label(names[m->Item],40,110,white,1.15);
 label(m->Active<0?TEXT("Right arm active"):TEXT("Left arm active"),40,140,white);
 label(m->Locked?(m->Locked<0?TEXT("Right elbow fault  /  backup"):TEXT("Left elbow fault  /  backup")):TEXT("Both arms available"),40,166,accent);
 label(FString::Printf(TEXT("Completed     %d"),m->Done),40,202,white);
 label(m->Pending<0?TEXT("Queue    Automatic"):FString::Printf(TEXT("Next    %s"),names[m->Pending]),40,231,muted);
 DrawRect(FLinearColor(.006,.014,.022,.88),24,Canvas->SizeY-54,781,37);
 label(TEXT("Queue    1 Cube    2 Cylinder    3 Sphere       F Fault trial       Space Pause       R Restart"),40,Canvas->SizeY-44,white);
}

void ANovaTask::Walk(double dt){
 double prev=WalkTime;
 WalkTime+=Mission==4?-dt:dt;
 if((prev<3.2&&WalkTime>=3.2)||(prev<5.3&&WalkTime>=5.3)||(prev>4.5&&WalkTime<=4.5))
 FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("walk%d.png"),int(WalkTime*10)),true,false);
 double u=FMath::Clamp(WalkTime-.8,0.,7.);
 double w=NovaGait::ease(WalkTime/.8)*(1-NovaGait::ease((WalkTime-7.8)/.8));
 auto f=NovaGait::sample(u,Profile);
 FVector off(f.offset.x,f.offset.y*w,f.offset.z*w);
 auto lane=[&](int index){return Route*FMath::Min(1.,FMath::Min(index,6-index)*.5);};
 int idx=f.step;
 double frac=u-idx;
 off.Y+=FMath::Lerp(lane(idx),lane(FMath::Min(idx+1,6)),NovaGait::ease((frac-.68)/.32));
 auto pose=[&](int i,FVector pivot,FVector dest,FQuat q){
 if(Parts[i])Parts[i]->SetWorldLocationAndRotation(dest-q.RotateVector(pivot),q);
 };
 pose(0,FVector::ZeroVector,off,FQuat::Identity);
 FVector neck(0,0,158);
 pose(1,neck,neck+off,FQuat(FVector::UpVector,.05*w*f.swing));
 for(int j=0;j<2;j++){
 double sign=j?1.:-1.;
 FVector hip(0,sign*11.7,111),k(0,sign*11.7,78),a(0,sign*11.7,38);
 double lateral=j==f.stance?lane(idx):FMath::Lerp(lane(FMath::Max(0,idx-1)),lane(FMath::Min(idx+1,6)),NovaGait::ease((frac-.14)/.4));
 FVector h=hip+off,b=a+FVector(f.foot[j].x,lateral,f.foot[j].z);
 FVector v(f.knee[j].x,f.knee[j].y,f.knee[j].z);
 FVector knee=h+v;
 if(w<1||Route!=0){
 FVector d=b-h;
 double len=d.Size();
 if(len>73.01){Mission=6;UE_LOG(LogTemp,Warning,TEXT("LAB11 BLOCK reach %.2f"),len);return;}
 double along=(len*len-511.)/(2*len);
 FVector unit=d.GetSafeNormal();
 knee=h+unit*along+(FVector::ForwardVector-unit*unit.X).GetSafeNormal()*FMath::Sqrt(FMath::Max(0.,1089.-along*along));
 }
 int n=10+3*j;
 pose(n,hip,h,FQuat::FindBetweenNormals(FVector::DownVector,(knee-h).GetSafeNormal()));
 pose(n+1,k,knee,FQuat::FindBetweenNormals(FVector::DownVector,(b-knee).GetSafeNormal()));
 pose(n+2,a,b,FQuat::Identity);
 FVector shoulder(0,sign*27,148);
 FQuat arm(FVector::RightVector,sign*.24*w*f.swing);
 for(int l=j?7:2;l<(j?10:7);l++)pose(l,shoulder,shoulder+off,arm);
 }
 if(Mission==4){
 FVector tip;
 if(Requested==2){
    const FVector left=Arm(-1,FVector(24,-4,135),1);
    const FVector right=Arm(1,FVector(24,4,135),1);
    if(left.ContainsNaN() || right.ContainsNaN() ||
       FVector::Dist(left,FVector(24,-4,135))>.4 || FVector::Dist(right,FVector(24,4,135))>.4){
        Mission=6; Walking=false; UE_LOG(LogTemp,Warning,TEXT("DUAL BLOCK contact lost")); return;
    }
    tip=(left+right)*.5;
    if(WalkTime<=0)UE_LOG(LogTemp,Display,TEXT("DUAL RETURN gap=%.3f"),FVector::Dist(left,right));
 }else tip=Arm(Gripper,FVector(24,Gripper*19,135),1);
 for(int i=(Requested==2||Gripper<0)?2:7;i<((Requested!=2&&Gripper<0)?7:10);i++)Parts[i]->AddWorldOffset(off);
 Objects[Requested]->SetWorldLocation(tip+off);
 if(WalkTime<=0){FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports/returned.png"),true,false);Mission=5;Walking=false;
 UE_LOG(LogTemp,Display,TEXT("LAB16 DELIVER id=%d side=%d error=%.3f"),Requested,Gripper,FVector::Dist(Objects[Requested]->GetComponentLocation(),FVector(-168,Requested==2?0:Gripper*19,135)));
 UE_LOG(LogTemp,Display,TEXT("LAB11 RETURN %s"),*Objects[Requested]->GetComponentLocation().ToString());}
 }
 if(LabCam){
 double blend=NovaGait::ease((WalkTime-6.8)/1.8);
 FVector eye=FMath::Lerp(FVector(off.X+230,-455,186),ViewPos,blend);
 LabCam->SetActorLocationAndRotation(eye,FQuat::Slerp((FVector(off.X,0,97)-eye).Rotation().Quaternion(),ViewRot,blend));
 }
 if(WalkTime>=8.6){
 Walking=false;
 for(auto* p:Parts)if(p)p->SetWorldLocationAndRotation(FVector::ZeroVector,FQuat::Identity);
 if(Mission==2){Mission=3;Time=0;Checking=0;UE_LOG(LogTemp,Display,TEXT("LAB11 ARRIVED"));return;}
 Plan();
 }
}

bool ANovaTask::Scan(bool monitor){
 Sensor->CaptureScene();
 TArray<FFloat16Color> img;
 if(!Sensor->TextureTarget->GameThread_GetRenderTargetResource()->ReadFloat16Pixels(img)||img.Num()!=512*512)return false;
 // Orthographic projection at 2 pixels/cm. Group adjacent occupied image columns.
 struct FShape {int Count=0,Flat=0; double X=0,Y=0;};
 FShape columns[112],found;
 int barriers=0,matches=0;
 double ox=0,oy=0;
 for(int i=0;i<img.Num();i++){
    double x=-48+(255.5-i/512)*.5,y=(i%512-255.5)*.5;
    float z=img[i].R.GetFloat();
    if(FMath::Abs(z-195)<1 && x<0){barriers++;ox+=x;oy+=y;}
    int col=i%512-200;
    if(col<0||col>=112||x<10||x>30||z<138||z>144||!FMath::IsFinite(z))continue;
    auto& c=columns[col]; c.Count++; c.X+=x; c.Y+=y;
    if(FMath::Abs(z-139)<.65)c.Flat++;
 }
 if(barriers<950||barriers>1100)return false;
 ox/=barriers;oy/=barriers;
 if(FMath::Abs(ox+96)>1)return false;
 if(monitor && FMath::Abs(Route-oy)<34)return false;
 if(monitor && (Mission==4 || Unified))return true;
 for(int j=0;j<112;){
    if(!columns[j].Count){j++;continue;}
    FShape obj;
    while(j<112 && columns[j].Count){
        auto& c=columns[j++];obj.Count+=c.Count;obj.Flat+=c.Flat;obj.X+=c.X;obj.Y+=c.Y;
    }
    int id=-1;
    if(obj.Flat==obj.Count){
        if(obj.Count>=230 && obj.Count<=280)id=0;
        if(obj.Count>=110 && obj.Count<=165)id=1;
    }else if(obj.Count>=175 && obj.Count<=220 && obj.Flat<120)id=2;
    if(!monitor)UE_LOG(LogTemp,Display,TEXT("LAB16 SHAPE class=%d pixels=%d flat=%d"),id,obj.Count,obj.Flat);
    if(id==Requested){found=obj;matches++;}
 }
 if(matches!=1)return false;
 FVector point(found.X/found.Count,found.Y/found.Count,117);
 if(monitor)return FVector::Dist(point,Target)<.6;
 if(FVector::Dist(point,Objects[Requested]->GetComponentLocation())>.6)return false;
 if(FParse::Param(FCommandLine::Get(),TEXT("NovaVision"))){
    TArray<uint8> pixels;
    for(int row=100;row<140;row++){
        for(int col=208;col<304;col++){
            float depth=img[row*512+col].R.GetFloat();
            pixels.Add(depth>=138 && depth<=144 ? uint8(255-(depth-138)*32) : 0);
        }
    }
    if(!FFileHelper::SaveArrayToFile(pixels,*(FPaths::ProjectDir()/FString::Printf(TEXT("Reports/vlm%d.raw"),BatchIndex))))return false;
 }
 Target=point;
 Gripper=Target.Y>0?1:-1;
 UE_LOG(LogTemp,Display,TEXT("LAB16 PLAN id=%d y=%.2f side=%d"),Requested,Target.Y,Gripper);
 UE_LOG(LogTemp,Display,TEXT("LAB11 depth target pixels %d barrier pixels %d"),found.Count,barriers);
 Route=0;
 for(double trial:{0.,-12.,12.,-18.,18.,-24.,24.}){
 if(FMath::Abs(trial-oy)<34)continue;
 Route=trial;
 UE_LOG(LogTemp,Display,TEXT("LAB11 ALLOW target %.2f %.2f barrier %.2f %.2f detour %.1f"),Target.X,Target.Y,ox,oy,Route);
 return true;
 }
 return false;
}
// One atomic packet per physics step. Deletion acknowledges the applied pose.
void ANovaTask::BalanceStep(double dt){
 BalanceWait+=dt;
 if(BalanceResult){
    if(BalanceWait>2.)FPlatformMisc::RequestExit(false);
    return;
 }
 auto stop=[&](){
    UE_LOG(LogTemp,Error,TEXT("BALANCE STOP frame=%d"),BalanceTick);
    BalanceResult=-1;BalanceWait=0;
 };
 if(BalanceWait>12 || !Objects[2] || BalanceToken.Len()!=24){stop();return;}
 for(int i=0;i<24;++i)if(!FChar::IsHexDigit(BalanceToken[i])){stop();return;}
 if(!BalanceTick && LabCam){
    if(Barrier)Barrier->SetVisibility(false);
    FVector eye(225,-296,177);
    LabCam->SetActorLocationAndRotation(eye,(FVector(Unified?-192.:-161.,0,104)-eye).Rotation());
 }
 BalanceClock=FMath::Min(.04,BalanceClock+dt);
 if(BalanceClock<.02)return;
 const FString path=FPaths::ProjectDir()/TEXT("Reports")/(BalanceToken+TEXT(".pose"));
 if(!FPaths::FileExists(path))return;
 TArray<uint8> raw;
 const bool body24=FParse::Param(FCommandLine::Get(),TEXT("Body24"));
 const bool cross25=body24 && FParse::Param(FCommandLine::Get(),TEXT("Cross25"));
 const int count=cross25?70:body24?68:54;
 const int maxFrames=cross25?551:body24?400:200;
 double data[70]={};
 if(!FFileHelper::LoadFileToArray(raw,*path)||raw.Num()!=int(count*sizeof(double))){stop();return;}
 FMemory::Memcpy(data,raw.GetData(),raw.Num());
 for(double x:data)if(!FMath::IsFinite(x)){stop();return;}
 if(data[0]!=BalanceTick+1 || data[0]>maxFrames || data[1]<0 || data[2]<0 ||
    (body24 ? !(data[4]==-1 || (data[4]==0 && data[0]<maxFrames) || (data[4]==1 && data[0]>200)) : !(data[4]==-1 || data[4]==(data[0]==200?1:0) || (data[0]==200 && data[4]==2)))){stop();return;}
 if(cross25){
    if(!Barrier || !Brace || FMath::Abs(data[68])>10 || !(data[69]==0 || data[69]==1 || data[69]==2) ||
       (data[4]==1 && data[69]!=2)){stop();return;}
    CrossHold=data[69]==1;
    Barrier->SetVisibility(data[69]>0 && FMath::Abs(data[68])<2.1);
    Barrier->SetWorldLocation(FVector(-65,-100*data[68],52));
 }
 for(int j=0;j<(body24?9:7);++j){
    const double* b=data+5+7*j;
    if(FVector(b[0],b[1],b[2]).Size()>3 || !FQuat(b[4],b[5],b[6],b[3]).IsNormalized()){stop();return;}
 }
 for(auto* piece:Parts)if(!piece){stop();return;}
 for(int i=0;i<16;++i){
    int j=i<10?0:i-9;
    if(body24 && i>=2 && i<10)j=i<7?7:8;
    const double* b=data+5+7*j;
    // Reflect the lateral axis between MuJoCo and Unreal, metres to cm.
    const FVector dest((Unified?-192.:-161.)+100*b[0],-100*b[1],30+100*b[2]);
    const FQuat rotation(-b[4],b[5],-b[6],b[3]);
    const FVector pivot=j>=7?FVector(0,j==7?-27:27,148):FVector(0,j==0?0.:(j<=3?-11.7:11.7),j==0?111.:(j%3==1?111.:j%3==2?78.:38.));
    if(i==0 && Brace)Brace->SetWorldLocationAndRotation(cross25?dest+rotation.RotateVector(FVector(15,0,22)):dest,rotation);
    Parts[i]->SetWorldLocationAndRotation(dest-rotation.RotateVector(pivot),rotation);
 }
 BalanceClock-=.02;BalanceWait=0;BalanceTick++;
 TiltDeg=data[1];DriftCm=data[2];PushN=data[3];BalanceResult=int(data[4]);
 if(!IFileManager::Get().Delete(*path,true)){stop();return;}
 const bool lateral = FParse::Param(FCommandLine::Get(),TEXT("Stance23"));
 if(cross25){
    if(BalanceTick==55 || BalanceTick==68 || BalanceTick==200 || BalanceTick==275 || BalanceTick==360 || BalanceResult){
        UE_LOG(LogTemp,Display,TEXT("CROSS25 frame=%d stage=%.0f obstacle=%.3f tilt=%.4f status=%d"),BalanceTick,data[69],data[68],TiltDeg,BalanceResult);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("cross25-%d.png"),BalanceTick),true,false);
    }
    return;
 }
 if(body24){
    if(BalanceTick==55 || BalanceTick==68 || BalanceTick==200 || BalanceTick==312 || BalanceResult){
        UE_LOG(LogTemp,Display,TEXT("BODY24 frame=%d tilt=%.4f cm=%.4f force=%.3f status=%d"),BalanceTick,TiltDeg,DriftCm,PushN,BalanceResult);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("body24-%d.png"),BalanceTick),true,false);
    }
    return;
 }
 if(lateral && BalanceTick==66){
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports/step23.png"),true,false);
 }
 if(BalanceTick==55 || BalanceResult){
    UE_LOG(LogTemp,Display,TEXT("BALANCE frame=%d tilt=%.4f drift=%.4f force=%.2f status=%d"),BalanceTick,TiltDeg,DriftCm,PushN,BalanceResult);
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/(lateral?(BalanceResult?TEXT("settled23.png"):TEXT("push23.png")):(BalanceResult?TEXT("settled16.png"):TEXT("push16.png"))),true,false);
 }
}

void ANovaTask::CellStep(double dt){
 CellWait+=dt;
 if(CellDone){if(CellWait>2.)FPlatformMisc::RequestExit(false);return;}
 auto stop=[&](){
    UE_LOG(LogTemp,Warning,TEXT("CELL STOP frame=%d"),CellFrame);
    CellLabel=TEXT("STOPPED");CellDone=true;CellWait=0;
 };
 const double waitLimit = (Adaptive22 && CellLabel==TEXT("SCAN / RGB")) ? 60. : 15.;
 if(CellWait>waitLimit || CellToken.Len()!=24 || !Sensor || !Jaws[0]){stop();return;}
 for(int i=0;i<24;++i)if(!FChar::IsHexDigit(CellToken[i])){stop();return;}
 CellTime=FMath::Min(.04,CellTime+dt);
 if(CellTime<.02 || (CellFrame==0 && CellWait<1.5))return;
 const FString base=FPaths::ProjectDir()/TEXT("Reports")/CellToken;
 const FString path=base+TEXT(".step");
 if(!FPaths::FileExists(path))return;
 TArray<uint8> raw;
 double d[29];
 if(!FFileHelper::LoadFileToArray(raw,*path)||raw.Num()!=sizeof(d)){stop();return;}
 FMemory::Memcpy(d,raw.GetData(),sizeof(d));
 for(double v:d)if(!FMath::IsFinite(v)||FMath::Abs(v)>10000){stop();return;}
 // Sequence, phase, arm, jaw centre XYZ and half opening, bilateral contact, three poses.
 if(d[0]!=CellFrame+1 || d[1]<0 || d[1]>9 || int(d[1])!=d[1] || FMath::Abs(d[2])!=1 || d[6]<3 || d[6]>9){stop();return;}
 int phase=int(d[1]),side=int(d[2]);
 const TCHAR* labels[]={TEXT("SCAN / RGB"),TEXT("APPROACH"),TEXT("CLOSE JAWS"),TEXT("LIFT / CONTACT"),TEXT("TRANSFER"),TEXT("LOWER"),TEXT("RELEASE"),TEXT("RETRACT"),TEXT("VERIFIED"),TEXT("UNKNOWN / HOLD")};
 CellLabel=labels[phase];
 FVector center(d[3],d[4],d[5]);
 if((phase>=3 && phase<=5 && d[7]!=1) || FVector::Dist(Arm(side,center,phase>=2&&phase<=5?1:0),center)>.5){stop();return;}
 Arm(-side,FVector(0,-side*30.4,89),0);
 for(int i=0;i<2;++i)Jaws[i]->SetWorldLocation(center+FVector((2*i-1)*d[6],0,0));
 for(int i=0;i<3;++i){
    double* b=d+8+7*i;
    FQuat q(-b[4],b[5],-b[6],b[3]);
    if(!q.IsNormalized()||b[2]<110||b[2]>150){stop();return;}
    Objects[i]->SetWorldLocationAndRotation(FVector(b[0],b[1],b[2]),q);
 }
 if(phase==0){
    Sensor->CaptureScene();
    TArray<FFloat16Color> img;
    if(!Sensor->TextureTarget->GameThread_GetRenderTargetResource()->ReadFloat16Pixels(img)||img.Num()!=512*512){stop();return;}
    TArray<uint8> rgb;rgb.Reserve(512*512*3);
    for(auto& px:img){
        FLinearColor c(px.R.GetFloat(),px.G.GetFloat(),px.B.GetFloat());
        const float scale=255.f/FMath::Max(.1f,FMath::Max3(c.R,c.G,c.B));
        for(float v:{c.R,c.G,c.B})rgb.Add(uint8(FMath::Clamp(v*scale,0.f,255.f)));
    }
    if(!FFileHelper::SaveArrayToFile(rgb,*(base+TEXT(".rgb")))){stop();return;}
    ++CellScan;
 }
 if(phase==4 && CellScan==1 && !CellShot){
    CellShot=true;
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports/lift19.png"),true,false);
 }
 if(phase==8||phase==9){
    CellDone=true;
    UE_LOG(LogTemp,Display,TEXT("CELL END phase=%d scans=%d steps=%d"),phase,CellScan,CellFrame+1);
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports/result19.png"),true,false);
 }
 if(!IFileManager::Get().Delete(*path,true)){stop();return;}
 CellFrame++;CellTime-=.02;CellWait=0;
}

// Unified mission: keep one world and one clock for stage transitions.
void ANovaTask::MissionStep(double dt){
 auto halt=[&](const TCHAR* reason){
    Stage20=3;CellLabel=reason;CellWait=0;
    UE_LOG(LogTemp,Warning,TEXT("V20 STOP %s"),reason);
 };
 if(Stage20==3){CellWait+=dt;if(CellWait>1.5)FPlatformMisc::RequestExit(false);return;}
 if(Stage20==0){
    if(!BalanceResult){BalanceStep(dt);return;}
    if(BalanceResult!=1 || BalanceTick!=200){halt(TEXT("BALANCE"));return;}
    BalanceWait+=dt;
    if(BalanceWait<.6)return;
    Stage20=1;Mission=2;WalkTime=0;Checking=0;GateTime=0;HoldSeconds=0;Waiting=false;
    Barrier->SetVisibility(true);
    Sensor->CaptureSource=ESceneCaptureSource::SCS_SceneDepth;
    Sensor->OrthoWidth=256;
    Sensor->SetWorldLocation(FVector(-48,0,260));
    Route=Learned21?0:-24;
    UE_LOG(LogTemp,Display,TEXT("V20 RECOVERED"));
    return;
 }
 if(Stage20==1){
    const double step=FMath::Min(.06,dt);
    if(Learned21 || WalkTime>=2.)GateTime+=step;
    auto gate=[&](double t){if(Learned21)return GateFault?0.:46.*Ease((t-.8)/.9);return 15.*(1.-Ease(t/.45)+(GateFault?0.:Ease((t-2.)/.45)));};
    Barrier->SetWorldLocation(FVector(-96,gate(GateTime),43));
    Checking-=step;
    if(Checking<=0){
        Checking=.1;
        bool clear=Scan(true);
        if(clear && GateTime>0){
            for(int i=1;i<=20;++i){
                if(FMath::Abs(Route-gate(GateTime+.02*i))<34){clear=false;break;}
            }
        }
        if(Waiting==clear){
            UE_LOG(LogTemp,Display,TEXT("V20 %s walk=%.3f"),clear?TEXT("RESUME"):TEXT("HOLD"),WalkTime);
            if(!clear)FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports/hold20.png"),true,false);
        }
        Waiting=!clear;
    }
    if(Waiting){HoldSeconds+=step;if(HoldSeconds>4.)halt(TEXT("ROUTE"));return;}
    HoldSeconds=0;
    if(Learned21){
        if(!Advance21(step)){halt(TEXT("GAIT"));return;}
    }else Walk(step);
    if(Mission==3){
        Stage20=2;
        Sensor->CaptureSource=ESceneCaptureSource::SCS_SceneColorHDR;
        Sensor->OrthoWidth=64;
        Sensor->SetWorldLocation(FVector(25,0,260));
        for(auto* jaw:Jaws)jaw->SetVisibility(true);
        UE_LOG(LogTemp,Display,TEXT("V20 AT TABLE"));
    }
    return;
 }
 CellStep(dt);
}

// The biped keeps its MuJoCo state across the balance-to-walk transition.
bool ANovaTask::Advance21(double dt){
 if(Blend21>0){
    const double alpha=FMath::Min(1.,dt/Blend21);
    for(auto* part:Parts){
        part->SetWorldLocationAndRotation(part->GetComponentLocation()*(1.-alpha),
            FQuat::Slerp(part->GetComponentQuat(),FQuat::Identity,alpha));
    }
    Blend21-=dt;
    if(Blend21<=0)Mission=3;
    return true;
 }
 Age21+=dt;
 if(Age21>12.)return false;
 BalanceClock=FMath::Min(.04,BalanceClock+dt);
 if(BalanceClock<.02)return true;
 const FString file=FPaths::ProjectDir()/TEXT("Reports")/(BalanceToken+TEXT(".stride"));
 if(!FPaths::FileExists(file))return true;
 TArray<uint8> bytes;
 double d[57]={};
 const int32 expectedBytes=(Adaptive22?57:53)*int32(sizeof(double));
 if(!FFileHelper::LoadFileToArray(bytes,*file)||bytes.Num()!=expectedBytes)return false;
 FMemory::Memcpy(d,bytes.GetData(),expectedBytes);
 for(double x:d)if(!FMath::IsFinite(x))return false;
 if(d[0]!=Frame21+1||d[0]>200||d[1]<-.12||d[1]>1.97||FMath::Abs(d[2])>.36||
    (d[3]!=0 && d[3]!=1) || d[1]!=d[4] || d[2]!=d[5])return false;
 if(d[3]==1 && (d[1]<1.91||FMath::Abs(d[2])>.12))return false;
 for(int j=0;j<7;++j){
    const double* b=d+4+7*j;
    if(FVector(b[0],b[1],b[2]).Size()>3. || !FQuat(b[4],b[5],b[6],b[3]).IsNormalized())return false;
 }
 for(int i=0;i<16;++i){
    int j=i<10?0:i-9;
    const double* b=d+4+7*j;
    FVector dest(-192+100*b[0],-100*b[1],30+100*b[2]);
    FQuat rotation(-b[4],b[5],-b[6],b[3]);
    FVector pivot(0,j==0?0.:(j<=3?-11.7:11.7),j==0?111.:(j%3==1?111.:j%3==2?78.:38.));
    Parts[i]->SetWorldLocationAndRotation(dest-rotation.RotateVector(pivot),rotation);
 }
 if(Adaptive22){
    if(d[53]<0 || d[53]>56. || FMath::Abs(d[54])>.081 || FMath::Abs(d[55])>.101 || FMath::Abs(d[56])>.181)return false;
    if(!Force22 && d[53]>0.){
        UE_LOG(LogTemp,Display,TEXT("V22 PUSH frame=%d N=%.3f"),Frame21+1,d[53]);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports/push22.png"),true,false);
    }
    Force22=d[53];
    if(!Correcting22 && (d[54]!=0. || d[55]!=0. || d[56]!=0.)){
        Correcting22=true;
        UE_LOG(LogTemp,Display,TEXT("V22 ADAPT frame=%d hip=%.3f roll=%.3f phase=%.3f"),Frame21+1,d[54],d[55],d[56]);
    }
 }
 WalkTime=d[1];Frame21++;BalanceClock-=.02;Age21=0;
 const double mix=Ease((WalkTime-1.35)/.56);
 const FVector eye(38+100*WalkTime,-410,167);
 LabCam->SetActorLocationAndRotation(FMath::Lerp(eye,ViewPos,mix),
    FQuat::Slerp((FVector(-192+100*WalkTime,0,105)-eye).Rotation().Quaternion(),ViewRot,mix));
 if(Frame21==100)FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports/stride21.png"),true,false);
 if(d[3]==1){
    Blend21=.55;
    UE_LOG(LogTemp,Display,TEXT("V21 GAIT frames=%d x=%.4f y=%.4f"),Frame21,d[1],d[2]);
 }
 return IFileManager::Get().Delete(*file,true);
}

void ANovaTask::Replay26(float dt){
 auto* pc=GetWorld()->GetFirstPlayerController();
 if(!pc || !LabCam)return;
 const int total=Trace26.Num()/104;
 if(Demo304 && pc->WasInputKeyJustPressed(EKeys::T)){
    Teaching304=!Teaching304;
    First304=-1;Stroke304=0;Samples304.Reset();Path304.Reset();
    Cursor304=FIntPoint(0,0);
 }
 if(Teaching304){
    if(First304<0){
        if(pc->WasInputKeyJustPressed(EKeys::One))First304=0;
        if(pc->WasInputKeyJustPressed(EKeys::Two))First304=1;
        if(First304>=0)Path304.Add(Cursor304);
        return;
    }
    const int dx=int(pc->WasInputKeyJustPressed(EKeys::Right))-int(pc->WasInputKeyJustPressed(EKeys::Left));
    const int dy=int(pc->WasInputKeyJustPressed(EKeys::Down))-int(pc->WasInputKeyJustPressed(EKeys::Up));
    if((dx || dy) && Path304.Num()<256){
        Cursor304.X=FMath::Clamp(Cursor304.X+dx,-4,4);
        Cursor304.Y=FMath::Clamp(Cursor304.Y+dy,0,10);
        if(Path304.Last()!=Cursor304)Path304.Add(Cursor304);
    }
    if(pc->WasInputKeyJustPressed(EKeys::Enter) && Cursor304==FIntPoint(0,10)){
        FString data=Samples304;
        for(const FIntPoint& pt:Path304)
            data+=FString::Printf(TEXT("%d,%d,%d\n"),First304^Stroke304,pt.X,pt.Y);
        if(!Stroke304){
            Samples304=data;Stroke304=1;Cursor304=FIntPoint(0,0);
            Path304.Reset();Path304.Add(Cursor304);
        }else{
            const FString dest=FPaths::ProjectDir()/TEXT("Reports/teach304.csv");
            const FString temp=dest+TEXT(".tmp");
            if(FFileHelper::SaveStringToFile(data,*temp,FFileHelper::EEncodingOptions::ForceAnsi)
                && IFileManager::Get().Move(*dest,*temp,true)){
                Teaching304=false;Restart40=true;Freeze26=false;
            }
        }
    }
    return;
 }
 if(pc->WasInputKeyJustPressed(EKeys::SpaceBar))Freeze26=!Freeze26;
 if(Live40){
    if(pc->WasInputKeyJustPressed(EKeys::P))Push40=Push40==35?0:Push40==0?20:35;
    if(pc->WasInputKeyJustPressed(EKeys::G))Drop40=!Drop40;
    if(pc->WasInputKeyJustPressed(EKeys::R)){Restart40=true;Freeze26=false;}
    const FString file=FPaths::ProjectDir()/TEXT("Reports/live40.bin");
    Wait40+=dt;
    if(!Freeze26 && FPaths::FileExists(file)){
        TArray<uint8> data40;
        if(FFileHelper::LoadFileToArray(data40,*file) && data40.Num()==(Sorting302?912:832)){
            double row[114]={};
            FMemory::Memcpy(row,data40.GetData(),data40.Num());
            for(double v:row)if(!FMath::IsFinite(v))return;
            if(row[4]<20 || row[4]>33)return;
            const FString cmd=FString::Printf(TEXT("%d %d %d"),Push40,int(Drop40),int(Restart40));
            if(!FFileHelper::SaveStringToFile(cmd,*(file+TEXT(".cmd")),FFileHelper::EEncodingOptions::ForceAnsi))return;
            FMemory::Memcpy(Trace26.GetData(),row,832);
            if(!IFileManager::Get().Delete(*file))return;
            if(Sorting302){
                if(row[1]<=1 && FParse::Param(FCommandLine::Get(),TEXT("Order303"))){
                    FString order;
                    FFileHelper::LoadFileToString(order,*(FPaths::ProjectDir()/TEXT("Reports/active303.txt")));
                    Order303=order==TEXT("red")?TEXT("RED THEN GREEN"):order==TEXT("green")?TEXT("GREEN THEN RED"):TEXT("CHECK ORDER");
                    if(Demo304)FFileHelper::LoadFileToString(Source304,*(FPaths::ProjectDir()/TEXT("Reports/source304.txt")));
                    UE_LOG(LogTemp,Display,TEXT("ORDER303 %.0f %s"),row[0],*Order303);
                }
                Green302->SetWorldLocationAndRotation(FVector(-70+100*row[104],-100*row[105],23+100*row[106]),
                    FQuat(-row[108],row[109],-row[110],row[107]).GetNormalized());
                Gate302->SetWorldLocation(FVector(-70+100*row[111],-100*row[112],23+100*row[113]));
                if((row[0]==92000 || row[0]==92001) && (row[1]==345 || row[1]==700 || row[5]==1))
                    FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("sort-%.0f-%d.png"),row[0],int(row[1])),false,false);
            }
            Restart40=false;
            Wait40=0;
            if(row[4]!=LastStage30)UE_LOG(LogTemp,Display,TEXT("MISSION stage %.0f tick %.0f"),row[4],row[1]);
            LastStage30=int(row[4]);
            if(row[1]==1 || row[1]==500 || row[2]>0 || row[5]!=0)
                UE_LOG(LogTemp,Display,TEXT("NOVA40 seed %.0f tick %.0f force %.0f result %.0f"),row[0],row[1],row[2],row[5]);
        }
    }
 }else{
 if(pc->WasInputKeyJustPressed(EKeys::S))Slow26=!Slow26;
 if(pc->WasInputKeyJustPressed(EKeys::R)){Frame26=0;Acc26=0;}
 for(int sign:{-1,1})if(pc->WasInputKeyJustPressed(sign<0?EKeys::Left:EKeys::Right)){
    Freeze26=true;Frame26=(Frame26+total+sign)%total;Acc26=0;
 }
 if(!Freeze26){
    Acc26+=dt;
    const double* now=Trace26.GetData()+104*Frame26;
    const double interval=(now[1]==1 || (now[4]>=20 && now[1]==501) || (now[4]>=9 && now[4]<20 && (now[1]==65 || now[1]==145 || now[1]==520)) || Frame26+1==total || now[105]==1)?1.2:(Slow26?.08:.04);
    if(Acc26>=interval){
        Acc26=FMath::Min(.035,Acc26-interval);
        Frame26++;
        if(Frame26==total){
            Frame26=0;
            UE_LOG(LogTemp,Display,TEXT("NOVA26 loop %d frames=%d"),++Laps26,total);
        }
        if(Laps26==0 && (Frame26%300==0 || Frame26==30 || Frame26==165 || Frame26==1200 || (Trace26[4]>=20 && (Frame26==492 || Frame26==842 || Frame26==980)) || (Trace26[4]>=9 && (Frame26==105 || Frame26==525))) && FParse::Param(FCommandLine::Get(),TEXT("NovaShots"))){
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("editor%d-%d.png"),Trace26[4]>=20?29:Trace26[4]>=9?28:Trace26[4]>=4?27:26,Frame26),true,false);
        }
    }
 }
 }
 const double* d=Trace26.GetData()+104*Frame26;
 const bool recovery=d[4]>=4;
 auto pos=[&](int body){
    auto* b=d+6+7*(body-1);
    return FVector((recovery?-70:-161)+100*b[0],-100*b[1],(recovery?23:21)+100*b[2]);
 };
 auto rot=[&](int body){
    auto* b=d+6+7*(body-1);
    return FQuat(-b[4],b[5],-b[6],b[3]).GetNormalized();
 };
 for(int i=0;i<16;i++){
    int body=1;
    FVector pivot(0,0,111);
    if(i>=10){
        body=i-8;
        pivot=FVector(0,i<13?-11.7:11.7,((i-10)%3==0)?111.:((i-10)%3==1)?78.:38.);
    }else if(i>=2){
        bool left=i<7,upper=i==2 || i==7;
        body=(left?8:12)+(upper?0:1);
        pivot=FVector(0,(left?-1:1)*(upper?25:29),upper?152:127.5);
    }
    auto q=rot(body);
    Parts[i]->SetWorldLocationAndRotation(pos(body)-q.RotateVector(pivot),q);
 }
 for(int j=0;j<2;j++)Jaws[j]->SetWorldLocationAndRotation(pos(10+j),rot(10+j));
 if(WristShell[0]){
    // MuJoCo wrist_pitch is omitted from the 104-value packet. Both pads
    // share its rotation. Anchor to the forearm because jaws slide independently.
    const FQuat handQ=rot(10);
    const FVector wristCenter=pos(9)+rot(9).RotateVector(FVector(0,0,-23.5));
    const FQuat axle=handQ*FQuat(FVector::ForwardVector,UE_HALF_PI);
    for(auto* shell:WristShell)shell->SetWorldLocationAndRotation(wristCenter,axle);
    for(auto* rail:PalmRail)rail->SetWorldLocationAndRotation(
        wristCenter+handQ.RotateVector(FVector(0,0,-3.6)),handQ);
    for(int j=0;j<2;++j){
        const FVector padCenter=pos(10+j);
        const double side=j==0?1.:-1.;
        auto placeFinger=[&](int k,double y,double z){
            FingerMount[j][k]->SetWorldLocationAndRotation(
                padCenter+handQ.RotateVector(FVector(0,side*y,z)),handQ);
        };
        placeFinger(0,.35,3.3);
        placeFinger(1,1.,.4);
        placeFinger(2,1.52,1.6);
    }
    if(Live40 && FParse::Param(FCommandLine::Get(),TEXT("InspectHand")) && d[0]==77000 &&
       (d[1]==730 || d[1]==810 || d[1]==930 || d[1]==1170) && LastHandShot!=int(d[1])){
        LastHandShot=int(d[1]);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("Reports")/FString::Printf(TEXT("hand-%d.png"),LastHandShot),false,false);
    }
 }
 Brace->SetWorldLocationAndRotation(pos(14),rot(14));
 for(auto* jaw:Jaws)jaw->SetVisibility(!recovery || d[4]>=20);
 Brace->SetVisibility(!recovery || d[4]==8 || d[4]>=20);
 if(d[4]==8)Brace->SetWorldLocationAndRotation(pos(1)+rot(1).RotateVector(FVector(14,0,23)),rot(1));
 FVector focus(-161+100*d[6],0,116);
 if(recovery)focus=FVector(-70+45*d[6],-45*d[7],112);
 FVector eye=focus+(recovery?FVector(288,-415,88):FVector(253,-329,68));
 if(d[4]>=20){
    const double close=FParse::Param(FCommandLine::Get(),TEXT("Unified30"))?Ease((d[6]-.12)/.4):Ease((d[1]-180)/130.);
    focus=FMath::Lerp(FVector(-25,-8,112),FVector(7,-24,121),close);
    eye=focus+FMath::Lerp(FVector(254,-395,87),FVector(103,-180,100),close);
 }
 if(d[4]>=31){
    focus=FVector(-100,-10,90);
    eye=focus+FVector(190,-395,95);
 }
 LabCam->SetActorLocationAndRotation(eye,(focus-eye).Rotation());
 if(pc->GetViewTarget()!=LabCam)pc->SetViewTarget(LabCam);
}
