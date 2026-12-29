#pragma once
#include <cmath>
#include <algorithm>
#include "AnkleWeights.h"

namespace NovaAnkle {
inline double Action(double q,double v){
 double hidden[32],out=b2[0];
 for(int i=0;i<32;++i)
  hidden[i]=std::tanh(b0[i]+w0[2*i]*6*q+w0[2*i+1]*2*v);
 for(int i=0;i<32;++i){
  double z=b1[i];
  for(int j=0;j<32;++j)z+=w1[i*32+j]*hidden[j];
  out+=w2[i]*std::tanh(z);
 }
 return std::clamp(out,-1.,1.);
}
// Reduced fixed-ankle pendulum, SI units, 50 Hz policy and 250 Hz dynamics.
struct State {
 double q=.08,v=0;
 int tick=0;
 bool advance(){
  if(tick==75)v+=.35;
  const double u=Action(q,v);
  for(int j=0;j<5;++j){
   v+=.004*(118.5*std::sin(q)+60*u-v)/12.45;
   q+=.004*v;
   if(!std::isfinite(q)||std::abs(q)>=.45)return false;
  }
  ++tick;
  return true;
 }
 bool settled()const{return std::abs(q)<.04 && std::abs(v)<.1;}
};
}
