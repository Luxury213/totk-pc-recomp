// Focused-window keyboard control for the bounded, game-free native companion preview.
#pragma once
#include <windows.h>
#include <stdio.h>
#include <string.h>

typedef struct { unsigned char keys[256]; int started,closed; } CoopManualInput;
enum { COOP_MANUAL_CONNECT=1, COOP_MANUAL_STATUS=2 };

static void coop_manual_key(CoopManualInput *s,unsigned key,int down) {
    if (key>=256) return;
    s->keys[key]=(unsigned char)!!down;
    if (down && key==VK_ESCAPE) s->closed=1;
}

static void coop_manual_connect(HWND window,CoopManualInput *s,const char *source) {
    if (s->started || s->closed) return;
    memset(s->keys,0,sizeof s->keys);
    s->started=1;
    EnableWindow(GetDlgItem(window,COOP_MANUAL_CONNECT),FALSE);
    SetDlgItemTextA(window,COOP_MANUAL_STATUS,"Connecting...");
    SetWindowTextA(window,"Co-op controller: connecting...");
    SetFocus(window);
    printf("peer: manual connect requested by %s\n",source); fflush(stdout);
}

static void coop_manual_velocity(const CoopManualInput *s,float out[3]) {
    memset(out,0,3*sizeof *out);
    if (!s->started || s->closed || s->keys[VK_SPACE]) return;
    int x=(s->keys['D'] || s->keys[VK_RIGHT])-(s->keys['A'] || s->keys[VK_LEFT]);
    int z=(s->keys['S'] || s->keys[VK_DOWN])-(s->keys['W'] || s->keys[VK_UP]);
    // Keep diagonal speed within the existing two-metres-per-second native request bound.
    float scale=x && z ? 1.4142135f : 2.0f;
    out[0]=x*scale; out[2]=z*scale;
}

static LRESULT CALLBACK coop_manual_window_proc(HWND window,UINT message,WPARAM w,LPARAM l) {
    CoopManualInput *s=(CoopManualInput *)GetWindowLongPtrA(window,GWLP_USERDATA);
    if (message==WM_NCCREATE) {
        s=((CREATESTRUCTA *)l)->lpCreateParams;
        SetWindowLongPtrA(window,GWLP_USERDATA,(LONG_PTR)s);
    }
    if (s) {
        if (message==WM_COMMAND && LOWORD(w)==COOP_MANUAL_CONNECT && HIWORD(w)==BN_CLICKED) {
            coop_manual_connect(window,s,"button"); return 0;
        }
        if (message==WM_KEYDOWN && w==VK_RETURN) {
            coop_manual_connect(window,s,"keyboard"); return 0;
        }
        if (message==WM_KEYDOWN || message==WM_KEYUP) {
            coop_manual_key(s,(unsigned)w,message==WM_KEYDOWN); return 0;
        }
        if (message==WM_KILLFOCUS) { memset(s->keys,0,sizeof s->keys); return 0; }
        if (message==WM_ACTIVATE) {
            if (LOWORD(w)==WA_INACTIVE) memset(s->keys,0,sizeof s->keys);
            else SetFocus(window);
            return 0;
        }
        if (message==WM_LBUTTONDOWN || (message==WM_PARENTNOTIFY && LOWORD(w)==WM_LBUTTONDOWN)) {
            SetFocus(window); return 0;
        }
        if (message==WM_CLOSE) { s->closed=1; return 0; }
        if (message==WM_DESTROY) s->closed=1;
    }
    return DefWindowProcA(window,message,w,l);
}

static HWND coop_manual_window(CoopManualInput *input,int visible,int sustained) {
    HINSTANCE instance=GetModuleHandleA(NULL);
    WNDCLASSA wc={.lpfnWndProc=coop_manual_window_proc,.hInstance=instance,
        .hCursor=LoadCursor(NULL,IDC_ARROW),.hbrBackground=(HBRUSH)(COLOR_WINDOW+1),
        .lpszClassName="TotkCoopManualPreview"};
    if (!RegisterClassA(&wc) && GetLastError()!=ERROR_CLASS_ALREADY_EXISTS) return NULL;
    HWND window=CreateWindowExA(WS_EX_TOPMOST,wc.lpszClassName,"Co-op controller: click Connect",
        WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX,20,50,460,275,NULL,NULL,instance,input);
    if (!window) return NULL;
    const char *text=sustained ?
        "Click Connect, or press ENTER in this window.\r\n\r\nWASD / arrows: move on the world X/Z axes\r\nSPACE: brake    ESC: disconnect\r\nChanging focus stops movement.\r\n\r\nSession: up to five world minutes." :
        "Click Connect, or press ENTER in this window.\r\n\r\nWASD / arrows: move on the world X/Z axes\r\nSPACE: brake    ESC: disconnect\r\nChanging focus stops movement.\r\n\r\nPreview: at most 8 world seconds per attempt.";
    CreateWindowExA(0,"STATIC",text,
        WS_CHILD|WS_VISIBLE,12,12,430,140,window,NULL,instance,NULL);
    HWND button=CreateWindowExA(0,"BUTTON","Connect",WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_DEFPUSHBUTTON,
        12,160,130,30,window,(HMENU)(uintptr_t)COOP_MANUAL_CONNECT,instance,NULL);
    HWND status=CreateWindowExA(0,"STATIC","Waiting for Connect",WS_CHILD|WS_VISIBLE,
        12,200,430,40,window,(HMENU)(uintptr_t)COOP_MANUAL_STATUS,instance,NULL);
    if (!button || !status) { DestroyWindow(window); return NULL; }
    if (visible) {
        ShowWindow(window,SW_SHOWNORMAL);
        if (IsWindowVisible(window)) { SetForegroundWindow(window); SetFocus(window); }
    }
    return window;
}

static void coop_manual_dispatch(HWND window,MSG *message) {
    // Child buttons can own keyboard focus. Route Enter and active movement only within our own window.
    CoopManualInput *s=(CoopManualInput *)GetWindowLongPtrA(window,GWLP_USERDATA);
    if (s && (message->hwnd==window || IsChild(window,message->hwnd)) &&
        (message->message==WM_KEYDOWN || message->message==WM_KEYUP) &&
        (s->started || message->wParam==VK_RETURN || message->wParam==VK_ESCAPE)) {
        SendMessageA(window,message->message,message->wParam,message->lParam); return;
    }
    TranslateMessage(message); DispatchMessageA(message);
}

static int coop_manual_peer(CoopNet *net,const CoopNetConfig *config,int sustained) {
    CoopManualInput input={0};
    HWND window=coop_manual_window(&input,1,sustained);
    if (!window) { fprintf(stderr,"peer: cannot create controller window\n"); return 2; }
    printf("peer: controller window opened; click Connect or press Enter in that window\n"); fflush(stdout);
    uint64_t begin=plat_now_ns(),pulse=0,session=0,last_title=0;
    int connected=0,success=0;
    unsigned published=0;
    while (!input.closed && plat_now_ns()-begin<(sustained ? 600000000000ull : 180000000000ull)) {
        MSG message;
        while (PeekMessageA(&message,NULL,0,0,PM_REMOVE)) {
            coop_manual_dispatch(window,&message);
        }
        if (input.closed) break;
        if (input.started && !connected) { coop_net_configure(net,config); connected=1; }
        uint64_t now=plat_now_ns();
        if (connected) {
            CoopNetSnapshot view; coop_net_snapshot(net,&view);
            if (session && (!view.negotiated || view.session!=session)) break;
            if (sustained && session && !strcmp(view.notice,"npc-control-finished-v1")) { success=1; break; }
            if (view.negotiated) session=view.session;
            if (!pulse && view.negotiated && !strcmp(view.notice,"npc-velocity-ready-v1")) {
                pulse=now; printf("peer: manual native control ready\n"); fflush(stdout);
            }
            CoopSample sample={.generation=1,.flags=COOP_SAMPLE_PLAYER,.time_ns=now};
            if (pulse) coop_manual_velocity(&input,sample.velocity);
            coop_net_publish(net,&sample); published++;
            if (now-last_title>=200000000ull) {
                char title[160];
                snprintf(title,sizeof title,pulse ? (sustained ? "Co-op manual preview: %.1f s elapsed (five-world-minute session)" : "Co-op manual preview: %.1f s elapsed (8-world-second native limit)") :
                    "Co-op controller: connecting / waiting for native companion",pulse ? (double)(now-pulse)/1e9 : 0.);
                SetWindowTextA(window,title); last_title=now;
                SetDlgItemTextA(window,COOP_MANUAL_STATUS,pulse ? "Ready: use WASD/arrows in this window" :
                    view.error[0] ? view.error : view.negotiated ? "Connected. Preparing companion..." : "Connecting...");
            }
            // The native world-clock limit remains authoritative; this wall-clock ceiling only ends the peer.
            if (pulse && now-pulse>=(sustained ? 420000000000ull : 9000000000ull)) { success=1; break; }
        }
        plat_sleep_ms(20);
    }
    if (connected) {
        CoopSample stop={.generation=1,.flags=COOP_SAMPLE_PLAYER,.time_ns=plat_now_ns()};
        coop_net_publish(net,&stop); plat_sleep_ms(60);
    }
    DestroyWindow(window);
    printf("peer: manual preview closed: published %u, native ready %u, human acceptance unverified\n",published,pulse!=0);
    // Closing a ready preview is a normal disconnect, not proof of movement or completed human acceptance.
    return success || pulse ? 0 : 2;
}
