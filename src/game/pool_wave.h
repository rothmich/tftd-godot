#pragma once
#include <algorithm>
#include <cmath>
#include <vector>

namespace tftd {
// Cell-centred damped wave equation. Each base deck shares a grid across tile
// and render chunk boundaries. The dry neighbour condition is zero normal flow.
class PoolWave {
public:
    static constexpr int N = 8;
    static constexpr float dt = 1.f / 48.f;
    int width = 0, height = 0;
    std::vector<float> h, velocity;
    std::vector<unsigned char> wet;
    std::vector<int> cells;
    bool dirty = true;

    void reset(int cols, int rows) {
        width = cols*N + 2;
        height = rows*N + 2;
        wet.assign(width*height, 0);
        velocity.assign(width*height, 0);
        h.assign(width*height, 0);
        cells.clear();
        dirty = true;
    }
    void tile(int x, int y, bool water) {
        if (x<0 || y<0 || x*N>=width-2 || y*N>=height-2) return;
        const int start = (y*N+1)*width+x*N+1;
        if (bool(wet[start]) == water) return;
        for (int j=0; j<N; ++j) for (int i=0; i<N; ++i) {
            const int k=start+j*width+i;
            wet[k]=water;
            h[k]=velocity[k]=0;
        }
        dirty=true;
    }
    void index() {
        if (!dirty) return;
        cells.clear();
        for (int k=0; k<int(wet.size()); ++k) if (wet[k]) cells.push_back(k);
        dirty=false;
    }
    float diff(int k, int offset) const {
        return wet[k+offset] ? h[k+offset]-h[k] : 0.f;
    }
    // Velocity pulse with a surrounding trough to displace, rather than add, water.
    void disturb(float x, float y, float strength) {
        const int u=int(x*N)+1, v=int(y*N)+1;
        if (u<1 || v<1 || u>=width-1 || v>=height-1 || !wet[v*width+u]) return;
        const float radius = std::abs(strength)>1.0f ? 3.f : 1.8f;
        for (int b=std::max(1,v-6); b<=std::min(height-2,v+6); ++b)
            for (int a=std::max(1,u-6); a<=std::min(width-2,u+6); ++a) {
                const int k=b*width+a;
                if (!wet[k]) continue;
                float r=((a-u)*(a-u)+(b-v)*(b-v))/(radius*radius);
                velocity[k]+=strength*(1.f-r)*std::exp(-r);
            }
    }
    void step() {
        index();
        // 3.6 m/s, two metres per tile. Courant number 0.30 < 1/sqrt(2).
        constexpr float c=3.6f*N/2.f;
        for (int k:cells) {
            float lap=diff(k,-1)+diff(k,1)+diff(k,width)+diff(k,-width);
            velocity[k]=(velocity[k]+(c*c*lap-1.5f*h[k])*dt)*.982f;
        }
        for (int k:cells) h[k]=std::clamp(h[k]+velocity[k]*dt,-.19f,.19f);
    }
};
}
