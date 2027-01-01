#include "../Source/NovaMotion/Grip307.h"
#include <cassert>
#include <cstdio>
int main(){
    for(int shape=0;shape<3;shape++){
        const double radius=shape==1?3.3:4.;
        for(int mode=0;mode<4;++mode){
            FGrip307 g;
            auto run=[&](double t){g.advance(t,shape,radius,mode!=0,mode!=2,mode==3?2.:.18);};
            run(1);assert(g.contacts==0);
            run(1.5);assert(g.pad[1]!=g.pad[6]);
            run(2);assert(g.contacts==10);
            run(4.8);
            std::printf("shape %d mode %d peak %.3f mm stop %d boost %d z %.3f\n",shape,mode,10*g.peak,g.failed,g.boost,g.z);
            if(mode>=2){assert(g.failed);continue;}
            assert(!g.failed && g.boost==(mode==1) && std::abs(g.z-127)<.1);
            run(9);
            assert(!g.failed && g.contacts==0 && std::abs(g.x-32)<.1 && g.z==117);
        }
    }
}
