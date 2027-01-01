#pragma once
#include "Hands306.h"
// Planar compliant pinch. Positions in cm, forces in N, time in seconds.
struct FGrip307 {
    double x=20,z=117,vx=0,vz=0,force=0,peak=0;
    double pad[10]={},pressure[10]={};
    int ticks=0,contacts=0;
    bool boost=false,failed=false;
    static constexpr double step=.002;
    void advance(double time,int shape,double radius,bool disturb=true,bool feedback=true,double mass=.18){
        while((ticks+1)*step<=time && !failed){
            const double t=++ticks*step;
            const auto pose=Hands306::sample(t);
            const auto prev=Hands306::sample(t-step);
            const double dx=pose.x-x,dz=pose.z-z;
            if(t>2.2 && t<5.9){
                peak=std::max(peak,dz);
                if(feedback && dz>.12)boost=true;
                if(dz>2.5 || std::abs(dx)>2.5){failed=true;break;}
            }
            double normal[2]={};
            contacts=0;
            for(int i=0;i<10;++i){
                const double u=Hands306::fingerX(i%5),v=i%5==4?2.3:-.7;
                const double nominal=Hands306::surface(shape,radius,u,v);
                const double open=1-Hands306::ramp((t-1-.018*i)/.75)+Hands306::ramp((t-6-.018*i)/.75);
                const double target=nominal+8*open-(boost?.27:.105)*(1-open);
                if(ticks==1)pad[i]=target;
                pad[i]+=std::clamp(target-pad[i],-.05,.05);
                double edge=Hands306::surface(shape,radius,u+dx,v+dz);
                if(std::abs(u+dx)>radius || std::abs(v+dz)>4)edge=0;
                pressure[i]=std::clamp(5*(edge-pad[i]),0.,2.);
                normal[i/5]+=pressure[i];
                if(pressure[i]>.01)++contacts;
            }
            force=normal[0]+normal[1];
            const double mu=disturb && t>=3.3 && t<4.7?.22:.75;
            const double limit=100*mu*2*std::min(normal[0],normal[1])/mass;
            // Tangential compliance with a Coulomb friction cap and gravity.
            const double ax=4000*dx+110*((pose.x-prev.x)/step-vx);
            const double az=981+4000*dz+110*((pose.z-prev.z)/step-vz);
            const double scale=std::min(1.,limit/std::max(.001,std::hypot(ax,az)));
            vx+=step*scale*ax;
            vz+=step*(scale*az-981);
            x+=step*vx;z+=step*vz;
            if(z<=117){z=117;vz=0;if(!contacts)vx=0;}
        }
    }
};
