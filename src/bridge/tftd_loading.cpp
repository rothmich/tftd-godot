#include "bridge/tftd_loading.h"
#include <cmath>
#include <chrono>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif
using namespace godot;
static constexpr int W=2880,H=1680;

void TftdLoading::_bind_methods() {
    ClassDB::bind_method(D_METHOD("start","window","frames","title","category"),&TftdLoading::start);
    ClassDB::bind_method(D_METHOD("stage","index","caption"),&TftdLoading::stage);
    ClassDB::bind_method(D_METHOD("stop"),&TftdLoading::stop);
    ClassDB::bind_method(D_METHOD("frame_count"),&TftdLoading::frame_count);
    ClassDB::bind_method(D_METHOD("snapshot"),&TftdLoading::snapshot);
}
bool TftdLoading::start(int64_t window, Array sequence, String name, String group) {
#ifndef _WIN32
    return false;
#else
    if (!window || sequence.is_empty() || worker.joinable()) return false;
    for (int i=0;i<sequence.size();++i) frames.push_back(sequence[i]);
    title=name.wide_string().get_data();
    category=group.wide_string().get_data();
    stopped=false;
    worker=std::thread(&TftdLoading::play,this,window);
    return true;
#endif
}
void TftdLoading::stage(int index,String text) {
    std::lock_guard guard(lock);
    caption=text.wide_string().get_data();
    step=index;
}
void TftdLoading::stop() {
    stopped=true;
    if (worker.joinable()) worker.join();
    frames.clear();
}
Ref<Image> TftdLoading::snapshot() {
    std::lock_guard guard(lock);
    if (preview.is_empty()) return {};
    return Image::create_from_data(W,H,false,Image::FORMAT_RGB8,preview);
}

#ifdef _WIN32
// The main viewport cannot repaint during synchronous map and shader creation.
// Use an independent non-activating surface. Never touch the live scene tree.
void TftdLoading::play(int64_t window) {
    HWND host=reinterpret_cast<HWND>(window);
    HWND panel=CreateWindowExW(WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW|WS_EX_TRANSPARENT,
        L"STATIC",L"",WS_POPUP|WS_DISABLED,0,0,1,1,nullptr,nullptr,GetModuleHandleW(nullptr),nullptr);
    if (!panel) return;
    HDC win=GetDC(panel), dc=CreateCompatibleDC(win);
    BITMAPINFO info{};
    info.bmiHeader={sizeof(BITMAPINFOHEADER),W,-H,1,32,BI_RGB};
    void *bits=nullptr;
    HBITMAP bitmap=CreateDIBSection(dc,&info,DIB_RGB_COLORS,&bits,nullptr,0);
    auto old=SelectObject(dc,bitmap);
    // Keep layout in the original design coordinates, rasterize at 2x.
    SetMapMode(dc,MM_ANISOTROPIC);
    SetWindowExtEx(dc,1440,840,nullptr);
    SetViewportExtEx(dc,W,H,nullptr);
    SetBkMode(dc,TRANSPARENT);
    SetStretchBltMode(win,HALFTONE);
    SetBrushOrgEx(win,0,0,nullptr);
    auto text=[&](int x,int y,int size,COLORREF color,const std::wstring &s,bool bold=false){
        HFONT font=CreateFontW(-size,0,0,0,bold?700:400,0,0,0,DEFAULT_CHARSET,0,0,ANTIALIASED_QUALITY,0,
                              size<=21?L"Consolas":L"Segoe UI");
        auto prior=SelectObject(dc,font);
        SetTextColor(dc,color);
        TextOutW(dc,x,y,s.c_str(),int(s.size()));
        SelectObject(dc,prior);
        DeleteObject(font);
    };
    auto rect=[&](int x,int y,int w,int h,COLORREF color){
        RECT r{x,y,x+w,y+h};
        SetDCBrushColor(dc,color);
        FillRect(dc,&r,(HBRUSH)GetStockObject(DC_BRUSH));
    };
    const COLORREF teal=RGB(80,234,213), dim=RGB(39,76,92), white=RGB(222,242,248), grey=RGB(131,173,191);
    auto *pix=static_cast<uint32_t*>(bits);
    using Clock=std::chrono::steady_clock;
    auto begin=Clock::now();
    Ref<Image> frame;
    frame.instantiate();
    while (!stopped && IsWindow(host) && bits) {
        auto tick=Clock::now();
        MSG msg;
        while (PeekMessageW(&msg,nullptr,0,0,PM_REMOVE)) DispatchMessageW(&msg);
        double t=std::chrono::duration<double>(tick-begin).count();
        int n=int(t*28)%frames.size();
        if (frame->load_jpg_from_buffer(frames[n])!=OK || frame->get_width()!=1152 || frame->get_height()!=1344) break;
        frame->convert(Image::FORMAT_RGB8);
        PackedByteArray rgb=frame->get_data();
        const auto *p=rgb.ptr();
        COLORREF bg=RGB(p[0],p[1],p[2]);
        rect(0,0,1440,840,bg);
        GdiFlush();
        for (int y=0;y<1344;++y) for (int x=0;x<1152;++x,p+=3)
            pix[(y+168)*W+294+x]=(p[0]<<16)|(p[1]<<8)|p[2];
        auto pen=SelectObject(dc,GetStockObject(DC_PEN));
        for (int j=0;j<180;++j) {
            double a=j*6.283185307/180, c=std::cos(a),s=std::sin(a);
            int r=j%15==0 ? 355 : j%5==0 ? 348 : 342;
            SetDCPenColor(dc,(j+180-int(t*35)%180)%180<9?teal:j%15==0?grey:dim);
            MoveToEx(dc,435+int(337*c),420+int(337*s),nullptr);
            LineTo(dc,435+int(r*c),420+int(r*s));
        }
        SelectObject(dc,pen);
        int index;
        std::wstring label;
        {std::lock_guard guard(lock);index=step;label=caption;}
        rect(848,204,29,3,teal);
        text(891,194,20,teal,L"X-COM  /  BATTLESCAPE");
        text(845,288,59,white,title,true);
        text(849,370,25,grey,category);
        text(850,522,25,white,label);
        for (int j=0;j<4;++j) rect(850+116*j,582,108,4,j<index?teal:dim);
        rect(850+116*index+int(39*(1-std::cos(5*t))),582,30,4,teal);
        text(850,610,18,grey,L"LOADING    0"+std::to_wstring(index+1)+L" / 04");
        for (int j=0;j<20;++j) {
            int h=int(4+15*std::pow(.5+.5*std::sin(j*.76-t*6),3));
            rect(1212+5*j,621-h/2,2,h,teal);
        }
        GdiFlush();
        if (presented==0 || presented%12==0) {
            PackedByteArray copy;
            copy.resize(W*H*3);
            auto *q=copy.ptrw();
            for(int i=0;i<W*H;++i){*q++=pix[i]>>16;*q++=pix[i]>>8;*q++=pix[i];}
            std::lock_guard guard(lock);
            preview=copy;
        }
        RECT area{};
        GetClientRect(host,&area);
        POINT xy{};
        ClientToScreen(host,&xy);
        int w=area.right,h=area.bottom;
        if (GetForegroundWindow()==host && !IsIconic(host) && w>0 && h>0) {
            SetWindowPos(panel,HWND_TOP,xy.x,xy.y,w,h,SWP_NOACTIVATE|SWP_SHOWWINDOW|SWP_NOOWNERZORDER);
            double scale=std::min(w/double(W),h/double(H));
            int cw=int(scale*W),ch=int(scale*H);
            int left=(w-cw)/2,top=(h-ch)/2;
            HBRUSH border=CreateSolidBrush(bg);
            RECT margins[]={{0,0,w,top},{0,top+ch,w,h},{0,top,left,top+ch},{left+cw,top,w,top+ch}};
            for(auto &r:margins) FillRect(win,&r,border);
            DeleteObject(border);
            StretchBlt(win,left,top,cw,ch,dc,0,0,1440,840,SRCCOPY);
        } else if (IsWindowVisible(panel)) ShowWindow(panel,SW_HIDE);
        ++presented;
        std::this_thread::sleep_until(tick+std::chrono::milliseconds(33));
    }
    SelectObject(dc,old);
    DeleteObject(bitmap);
    DeleteDC(dc);
    ReleaseDC(panel,win);
    DestroyWindow(panel);
}
#endif
