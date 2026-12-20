// Offline interception score. Build from repo root with C++20 and -Isrc plus
// src/loaders/{tftd_music,tftd_music_synth,tftd_orchestra}.cpp, then run
// render_interception <TFD directory> project/sounds/orchestra.bin cache/music
#include "loaders/tftd_music.h"
#include "loaders/tftd_orchestra.h"
#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
using namespace tftd;
namespace fs = std::filesystem;

namespace {
// Keep each original attack, release, bend and tempo. Split the fast string
// chords between desks, with restrained woodwind doubling on the upper voice.
std::vector<MusicEvent> arrange(const Tune &t, int id) {
    std::vector<MusicEvent> out;
    auto cc = [&](int c,int a,int b) { out.push_back({0,11,uint8_t(c),uint8_t(a),uint8_t(b)}); };
    auto desk = [&](int c,int p,int pan,int volume,int room) {
        out.push_back({0,12,uint8_t(c),uint8_t(p),0});
        cc(c,7,volume); cc(c,10,pan); cc(c,91,room);
    };
    // These channels carry only setup controllers in the three source cues.
    // Keep the violin doubling behind the repeated ensemble figure.
    desk(6,40,39,id==11?68:47,id==11?43:32);
    desk(7,42,81,79,26);
    desk(11,71,72,50,46);
    desk(13,60,49,id==10?47:53,30);
    for (auto e:t.events) {
        const int c=e.channel;
        if (c==6 || c==7 || c==11 || c==13) continue;
        const bool note=e.kind==8 || e.kind==9;
        // The high synth voice in 9 and 10 rings over the ostinato. Give its
        // melody to the recorded clarinet in a warmer register. In 10 the
        // bowed glass doubles that line an octave below the original voice.
        if ((id==9 || id==10) && c==0) {
            if(e.kind==12) e.a=71;
            if(note) e.a-=12;
        }
        if(id==10 && c==10 && e.kind==12) e.a=45; // plucked bass instead of the metallic piano attack
        if(id==10 && c==15 && e.kind==12) e.a=48; // soft strings under the reed
        if(e.kind==12 && c==5 && id==11) e.a=60; // horn carries the exposed high brass line
        if(e.kind==11 && e.a==7) {
            // Preserve controller swells. Tame massed attacks and leave space
            // for the bass ostinato; balance the reed against the strings.
            float f=1;
            // CC7 is squared in the player. These trims act before the
            // common loudness pass, leaving room for the clarinet and violins.
            if(c==0) f=.82f;
            if(c==1 && id==9) f=.84f;
            if(c==2) f=id==11?.84f:.73f;
            if(c==3) f=id==11?.91f:(id==10?.67f:.71f);
            if(c==5) f=id==9?.54f:(id==10?.57f:.93f);
            if(c==8) f=.66f;
            if(c==10) f=id==10?.57f:1.11f;
            if(c==12) f=id==9?.61f:.92f;
            if(c==15) f=id==10?.40f:.9f;
            e.b=uint8_t(std::min(127l,std::lround(e.b*f)));
        }
        if(e.kind==11 && e.a==10) e.b=uint8_t(64+(int(e.b)-64)*.72);
        if(e.kind==11 && e.a==91) e.b=uint8_t(std::min(76, int(e.b)/2+(c==12 || c==2?8:29)));
        if(c==3 && note) {
            if(e.a>=67) {
                auto lead=e; lead.channel=6; out.push_back(lead);
                if(e.kind==9 && e.b) e.b=uint8_t(std::max(1,int(e.b)*74/100));
            } else if(e.a<54) {
                e.channel=7;
            }
        }
        if(note && ((c==8 && id==9) || (c==5 && id==10 && e.a>=44))) {
            auto horn=e; horn.channel=13; out.push_back(horn);
        }
        if(note && c==5 && id==11 && e.a>=65) {
            auto winds=e; winds.channel=11; out.push_back(winds);
        }
        if((e.kind==14 || (e.kind==11 && (e.a==1 || e.a==11 || e.a==64))) && (c==3 || c==5 || c==8)) {
            auto copy=e;
            if(c==3) {
                copy.channel=6; out.push_back(copy);
                copy.channel=7; out.push_back(copy);
            } else if(c==(id==9?8:5)) {
                copy.channel=id==11?11:13; out.push_back(copy);
            }
        }
        out.push_back(e);
    }
    return out;
}
void wave(const fs::path &p,const MusicPcm &pcm) {
    std::ofstream f(p,std::ios::binary);
    f.exceptions(std::ios::badbit|std::ios::failbit);
    auto num=[&](uint32_t n,int bytes=4){for(int j=0;j<bytes;j++)f.put(char(n>>(8*j)));};
    uint32_t n=uint32_t(pcm.frames.size()*2);
    f<<"RIFF"; num(n+36); f<<"WAVEfmt "; num(16); num(1,2); num(2,2);
    num(pcm.rate); num(pcm.rate*4); num(4,2); num(16,2); f<<"data"; num(n);
    for(auto sample:pcm.frames)num(uint16_t(sample),2);
    f.close();
}
}
int main(int argc,char **argv) {
    if(argc!=4)return 1;
    fs::path sound=fs::path(argv[1])/"SOUND", dest=argv[3];
    auto tunes=load_music((sound/"GM.CAT").string(),load_driver_levels((sound/"DRIVERS.CAT").string()));
    std::ifstream bank(argv[2],std::ios::binary);
    Orchestra orchestra;
    if(tunes.size()<12 || !orchestra.load(std::vector<uint8_t>(std::istreambuf_iterator<char>(bank),{})))return 2;
    fs::create_directories(dest);
    for(int id=9;id<=11;id++) {
        auto &t=tunes[id];
        if(t.events.empty() || t.length<=0)return 3;
        auto music=render_music(arrange(t,id),t.length,true,id+1,nullptr,&orchestra);
        // The shared renderer normalizes each cue. Leave some headroom
        // here so the quieter strings do not push brass and bass back up.
        if (id==9 || id==10) {
            const double trim = std::pow(10.0, -1.6 / 20.0);
            for (auto &sample : music.frames) sample = int16_t(std::lround(sample * trim));
        }
        auto path=dest/("interception_"+std::to_string(id)+".wav");
        wave(path,music);
        std::cout<<path<<" "<<music.frames.size()/2<<" stereo frames\n"<<std::flush;
    }
}
