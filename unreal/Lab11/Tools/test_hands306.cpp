#include "../Source/NovaMotion/Hands306.h"
#include <cassert>
#include <cstdio>
int main(){
    using namespace Hands306;
    for(int shape=0;shape<3;++shape){
        const double radius=shape==1?3.3:4.;
        for(int i=0;i<=540;i++){
            auto p=sample(i/60.);
            assert(p.z<=117.00001 || p.close>.99999);
            const double reach=std::hypot(p.x,25-radius-1.35*p.spread-3,p.z+12-152);
            assert(reach<48 && reach>6);
            for(int digit=0;digit<5;++digit){
                double x=fingerX(digit),z=digit==4?2.3:-.7;
                double y=surface(shape,radius,x,z);
                assert(y>0 && y<=radius);
                assert(std::abs(y*y+(shape?x*x:0)+(shape==2?z*z:0)-radius*radius)<1e-7);
            }
        }
    }
    puts("1623 pose samples passed");
}
