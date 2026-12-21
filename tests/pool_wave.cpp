// Compile on its own with a C++20 compiler and -Isrc.
#include "game/pool_wave.h"
#include <cassert>
#include <iostream>
int main() {
    tftd::PoolWave pool;
    pool.reset(4,2);
    pool.tile(0,0,true);
    pool.tile(1,0,true);
    pool.tile(3,0,true);
    pool.index();
    assert(pool.cells.size()==3*pool.N*pool.N);
    pool.disturb(.45f,.5f,2.6f);
    float peak=0, adjacent=0, echo=0;
    for (int j=0;j<1000;++j) {
        pool.step();
        for (int k:pool.cells) {
            float v=std::abs(pool.h[k]);
            assert(std::isfinite(v) && v<=.19f);
            if (k%pool.width>3*pool.N) assert(v==0);
            if (k%pool.width>pool.N) adjacent=std::max(adjacent,v);
            if (j>64 && j<120 && k%pool.width<pool.N) echo=std::max(echo,v);
            if (j>=960) assert(v<.0001f);
            peak=std::max(peak,v);
        }
    }
    assert(peak>.02f && adjacent>.002f && echo>.0001f);
    pool.tile(1,0,false);
    pool.step();
    assert(pool.cells.size()==2*pool.N*pool.N);
    std::cout<<"Peak "<<peak<<", adjacent "<<adjacent<<", return "<<echo<<" m. Isolated and settled.\n";
}
