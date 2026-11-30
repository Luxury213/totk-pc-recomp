"""Exercise the real controller-window messages without reading or injecting global keyboard input."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HARNESS=r'''
#include <assert.h>
#include <math.h>
#include "coop_net.h"
#include "platform/platform.h"
#include "coop_manual_peer.h"
static void pump(HWND window) {
    MSG message;
    while (PeekMessageA(&message,NULL,0,0,PM_REMOVE)) coop_manual_dispatch(window,&message);
}
int main(void) {
    (void)coop_manual_peer;
    CoopManualInput state={0}; float v[3];
    HWND window=coop_manual_window(&state,0,0); assert(window);
    HWND button=GetDlgItem(window,COOP_MANUAL_CONNECT);assert(button && IsWindowEnabled(button));
    HWND status=GetDlgItem(window,COOP_MANUAL_STATUS);assert(status);
    assert(GetWindowLongPtrA(window,GWL_EXSTYLE)&WS_EX_TOPMOST);
    RECT client,button_rect,status_rect;GetClientRect(window,&client);
    GetWindowRect(button,&button_rect);MapWindowPoints(NULL,window,(POINT *)&button_rect,2);
    GetWindowRect(status,&status_rect);MapWindowPoints(NULL,window,(POINT *)&status_rect,2);
    assert(button_rect.top>=0 && button_rect.bottom<=client.bottom && status_rect.bottom<=client.bottom);
    SendMessageA(window,WM_KEYDOWN,'D',0);
    coop_manual_velocity(&state,v); assert(!v[0] && !v[1] && !v[2]);
    // Exercise the real message-pump path with the child control as the keyboard target.
    PostMessageA(button,WM_KEYDOWN,VK_RETURN,0);pump(window);
    assert(state.started && !IsWindowEnabled(button));
    char label[80];GetWindowTextA(status,label,sizeof label);assert(!strcmp(label,"Connecting..."));
    coop_manual_velocity(&state,v);assert(!v[0] && !v[2]); // connecting clears keys held before activation
    PostMessageA(window,WM_KEYDOWN,'D',0);pump(window);
    coop_manual_velocity(&state,v); assert(v[0]==2 && !v[1] && !v[2]);
    SendMessageA(window,WM_KEYDOWN,VK_UP,0);
    coop_manual_velocity(&state,v); assert(v[0]>1.4f && v[2]<-1.4f && v[0]*v[0]+v[2]*v[2]<=4.0001f);
    SendMessageA(window,WM_KEYDOWN,VK_LEFT,0);
    coop_manual_velocity(&state,v); assert(!v[0] && v[2]==-2);
    SendMessageA(window,WM_KEYDOWN,VK_SPACE,0);
    coop_manual_velocity(&state,v); assert(!v[0] && !v[2]);
    SendMessageA(window,WM_KEYUP,VK_SPACE,0);
    SendMessageA(window,WM_KILLFOCUS,0,0);
    coop_manual_velocity(&state,v); assert(!v[0] && !v[2]);
    SendMessageA(window,WM_KEYDOWN,'W',0); SendMessageA(window,WM_KEYDOWN,VK_UP,0);
    SendMessageA(window,WM_KEYUP,'W',0);
    coop_manual_velocity(&state,v); assert(v[2]==-2); // alias key still held
    SendMessageA(window,WM_KEYUP,VK_UP,0);
    coop_manual_velocity(&state,v); assert(!v[0] && !v[2]);
    SendMessageA(window,WM_KEYDOWN,'D',0);
    SendMessageA(window,WM_ACTIVATE,WA_INACTIVE,0);
    coop_manual_velocity(&state,v);assert(!v[0] && !v[2]);
    SendMessageA(window,WM_KEYDOWN,VK_ESCAPE,0);
    SendMessageA(window,WM_KEYDOWN,'D',0);
    coop_manual_velocity(&state,v); assert(state.closed && !v[0] && !v[2]);
    DestroyWindow(window);
    memset(&state,0,sizeof state);window=coop_manual_window(&state,0,1);assert(window);
    button=GetDlgItem(window,COOP_MANUAL_CONNECT);
    SendMessageA(button,BM_CLICK,0,0);assert(state.started && !IsWindowEnabled(button));
    SendMessageA(button,BM_CLICK,0,0);assert(state.started && !state.closed);
    DestroyWindow(window);
    puts("manual controller: child-target Enter, Connect button, queued movement, focus-loss brake and disconnect passed");
    return 0;
}
'''

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cc',default='C:/msys64/ucrt64/bin/clang.exe')
    args=ap.parse_args();output=ROOT/'build/tests';output.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PATH=str(Path(args.cc).parent)+os.pathsep+os.environ.get('PATH',''))
    with tempfile.TemporaryDirectory(prefix='coop-manual-',dir=output) as tmp:
        work=Path(tmp); (work/'check.c').write_text(HARNESS)
        subprocess.run([args.cc,'-std=gnu11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT/'runtime'),
            '-I',str(ROOT/'tools'),str(work/'check.c'),'-luser32','-o',str(work/'check.exe')],env=env,check=True)
        subprocess.run([str(work/'check.exe')],env=env,check=True)

if __name__=='__main__':main()
