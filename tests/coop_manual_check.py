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
int main(void) {
    (void)coop_manual_peer;
    CoopManualInput state={0}; float v[3];
    HWND window=coop_manual_window(&state,0,0); assert(window);
    SendMessageA(window,WM_KEYDOWN,'D',0);
    coop_manual_velocity(&state,v); assert(!v[0] && !v[1] && !v[2]);
    SendMessageA(window,WM_KEYDOWN,VK_RETURN,0);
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
    SendMessageA(window,WM_KEYDOWN,VK_ESCAPE,0);
    SendMessageA(window,WM_KEYDOWN,'D',0);
    coop_manual_velocity(&state,v); assert(state.closed && !v[0] && !v[2]);
    DestroyWindow(window);
    puts("manual controller: real window messages, opposing/alias keys, speed bound, brake, focus loss and disconnect passed");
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
