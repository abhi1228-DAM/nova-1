#pragma once
#include <cmath>
#include <algorithm>
namespace NovaGait {
inline double ease(double v){v=std::clamp(v,0.,1.);return v*v*v*(10+v*(-15+6*v));}
inline double pad(int i,int profile){
 const double stairs[]={0,3,6,4,2,0,0};
 const double uneven[]={0,2,1,5,2,3,0};
 return profile==0?0:profile==1?stairs[i]:uneven[i];
}
struct Pt{double x=0,y=0,z=0;};
struct Frame{Pt offset,foot[2],knee[2]; double margin=0,extension=0,swing=0;int step=0,stance=0;bool single=false;};
inline Frame sample(double t,int profile){
 Frame f;
 t=std::clamp(t,0.,7.);
 int i=std::min(6,int(t));
 double u=t-i;int s=i%2, m=1-s;
 int old=std::max(i-1,0),next=std::min(6,i+1);
 double swap=ease((u-.68)/.32);
 double stride=ease((u-.14)/.4);
 double rise=ease(u/.14),fall=ease((u-.54)/.14);
 double z0=pad(old,profile),z1=pad(next,profile),zs=pad(i,profile);
 double high=std::max({z0,z1,zs})+8.;
 f.step=i;f.stance=s;f.single=(u>0 && u<.68);
 f.foot[s]={32.*(i-6),0,zs};
 f.foot[m]={32.*(old-6+(next-old)*stride),0,z0+(high-z0)*rise-(high-z1)*fall};
 double shift=(s?1:-1)*8.5;
 f.offset={32.*(i-6+(next-i)*swap),shift*(1.-(i==6?1.:2.)*swap),zs+(z1-zs)*swap-13.+2.*std::sin(3.14159265*std::min(u/.68,1.))};
 f.swing=(s?1.:-1.)*(1-2*stride);
 f.margin=7.25-std::abs(f.offset.y-(s?11.7:-11.7));
 for(int j=0;j<2;j++){
  double x=f.foot[j].x-f.offset.x,y=-f.offset.y,z=f.foot[j].z-f.offset.z-73.;
  double d=std::sqrt(x*x+y*y+z*z),r=std::hypot(y,z);
  f.extension=std::max(f.extension,d);
  double a=(33.*33.-40.*40.+d*d)/(2*d),h=std::sqrt(std::max(0.,33.*33.-a*a));
  f.knee[j]={a*x/d+h*r/d,a*y/d-h*x*y/(d*r),a*z/d-h*x*z/(d*r)};
 }
 return f;
}
}
