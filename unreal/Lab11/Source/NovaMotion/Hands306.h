#pragma once
#include <cmath>
#include <algorithm>

namespace Hands306 {
inline double ramp(double t){
    t=std::clamp(t,0.,1.);
    return t*t*t*(10+t*(-15+6*t));
}
struct Pose {
    double x,z,close,spread;
};
inline Pose sample(double t){
    // Lift only after closure, then retract before returning empty.
    double close=ramp(t-1)-ramp(t-6);
    return {20+12*(ramp((t-3)/2)-ramp(t-8)),
            117+10*(ramp(t-2)-ramp(t-5)),
            close, 5*(1-close)};
}
inline double surface(int shape,double radius,double x,double z){
    if(!shape)return radius;
    return std::sqrt(std::max(0.,radius*radius-x*x-(shape==2?z*z:0.)));
}
inline double fingerX(int digit){
    return digit==4?-1.5:(digit-1.5)*1.5;
}
}
