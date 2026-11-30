"""Check actual linker wrapping, native forwarding and scoped activity guards without game bytes."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HARNESS=r'''
#include <assert.h>
#include <stdarg.h>
#include <stdlib.h>
#include "coop_activity.c"
const int rt_game_version=TEST_VERSION;
static unsigned char actor[0x230],component[0x220],table[0x100],body[0x160],other_body[0x160];
static unsigned char code[0x428]={1},caller_code[8]={2};
static unsigned char actor_after[sizeof actor],component_after[sizeof component],table_after[sizeof table];
static int live=1,armed=1,mode=12,bad_hash,bad_read,post_change,calls,reads,logs;
static int sustained,lease_valid=1;
static uint64_t result;
static uint32_t generation=3;
static int64_t now=9000000,observed=1000000;
static Cpu entered,expected;
static RtConfig config={.seconds=48};
const RtConfig *rt_config(void) { return &config; }
int cfg_int(const char *name) { assert(!strcmp(name,"TOTK_COOP_NATIVE_PROBE")); return mode; }
int coop_native_probe_figure_enabled(void) { return armed; }
int coop_native_probe_sustained_enabled(void) { return sustained; }
int coop_native_probe_activity_lease(uint64_t a,uint64_t b,uint32_t g,int64_t o,int64_t t) {
    assert(a==(uintptr_t)actor && b==(uintptr_t)body && g==generation && o==observed && t==now);
    return lease_valid;
}
int64_t frame_step_world_us(void) { return now; }
static int range(uint64_t at,size_t n,const void *p,size_t size) {
    return n<=size && at>=(uintptr_t)p && at-(uintptr_t)p<=size-n;
}
int mem_guest_readable(uint64_t at,uint64_t n) {
    return !bad_read && ((at==MOD_MAIN_BASE+0x3476e4ull && n==sizeof code) ||
        (at==MOD_MAIN_BASE+0x347470ull && n==sizeof caller_code) ||
        range(at,n,actor,sizeof actor) || range(at,n,component,sizeof component) || range(at,n,table,sizeof table));
}
int plat_mem_read(uint64_t at,void *dst,size_t n) {
    reads++;
    if (!mem_guest_readable(at,n)) return 0;
    if (at==MOD_MAIN_BASE+0x3476e4ull) memcpy(dst,code,n);
    else if (at==MOD_MAIN_BASE+0x347470ull) memcpy(dst,caller_code,n);
    else memcpy(dst,(const void *)(uintptr_t)at,n);
    return 1;
}
int coop_adapter_npc_probe_body(uint64_t at,uint64_t *b,uint32_t *g,int64_t *o) {
    if (!live || at!=(uintptr_t)actor) return 0;
    *b=(uintptr_t)((post_change==2 && calls) ? other_body : body);
    *g=generation; *o=observed; return 1;
}
void rt_sha256(const void *p,size_t n,unsigned char digest[32]) {
    static const unsigned char hash[32]={0x72,0xdb,0x42,0x23,0xaa,0xbe,0xd9,0xe6,0xfb,0x3c,0x64,0xbc,0x14,0x32,0x03,0x85,0x8e,0x66,0xd4,0x47,0x31,0x92,0x88,0xa4,0x86,0x28,0x43,0xff,0xb8,0x68,0xcc,0xe3};
    static const unsigned char chash[32]={0xef,0x22,0xdd,0x35,0x35,0xfb,0x89,0xfd,0xaa,0x76,0x3b,0xc9,0x04,0x5c,0x0c,0x44,0xbc,0x9c,0xd8,0x8b,0x90,0xbb,0x61,0x46,0xc1,0x31,0xf9,0xff,0xc9,0x64,0xe5,0x54};
    assert((n==sizeof code && *(const unsigned char *)p==1) || (n==8 && *(const unsigned char *)p==2));
    memcpy(digest,n==8 ? chash : hash,32);
    if (bad_hash==(n==8 ? 2 : 1)) digest[0]^=1;
    fesetround(FE_TOWARDZERO); feraiseexcept(FE_INVALID);
}
void rt_log(const char *fmt,...) { (void)fmt; logs++; }
void rt_fatal(const char *fmt,...) { (void)fmt; abort(); }
static void put64(void *p,size_t off,uint64_t v) { memcpy((char *)p+off,&v,8); }
static void put32(void *p,size_t off,uint32_t v) { memcpy((char *)p+off,&v,4); }
void native_predicate(Cpu *c) {
    assert(!memcmp(c,&entered,sizeof entered));
    assert(fegetround()==FE_DOWNWARD && (fetestexcept(FE_ALL_EXCEPT)&FE_DIVBYZERO));
    calls++;
    c->x[0]=result; c->x[8]=0x7788; c->v[7]=123456; c->fpsr=42;
    if (post_change==1) generation++;
    if (post_change==3) live=0;
    if (post_change==4) observed++;
    if (post_change==5) now=21000001;
    if (post_change==6) armed=0;
    if (post_change==7) put32(actor,0x24,5);
    if (post_change==8) lease_valid=0;
    memcpy(actor_after,actor,sizeof actor); memcpy(component_after,component,sizeof component);
    memcpy(table_after,table,sizeof table); expected=*c;
    feclearexcept(FE_ALL_EXCEPT); fesetround(FE_UPWARD); feraiseexcept(FE_INEXACT);
}
extern void f_70003476e4(Cpu *c);
static void reset(void) {
    memset(actor,0,sizeof actor); memset(component,0,sizeof component); memset(table,0,sizeof table);
    put64(actor,0x228,(uintptr_t)table); put32(actor,0x24,4); put32(actor,0x10,88);
    put64(component,0,MOD_MAIN_BASE+0x366c6c8ull); put64(component,0x18,(uintptr_t)actor);
    put64(table,0xf8,(uintptr_t)component);
    live=armed=1; mode=12; bad_hash=bad_read=post_change=calls=reads=logs=0;
    result=0; generation=3; now=9000000; observed=1000000;
    sustained=0;lease_valid=1;
    memset(&entered,0x57,sizeof entered); entered.x[0]=(uintptr_t)component; entered.x[30]=MOD_MAIN_BASE+0x347478ull;
}
static void check(int override) {
    Cpu c=entered;
    feclearexcept(FE_ALL_EXCEPT); fesetround(FE_DOWNWARD); feraiseexcept(FE_DIVBYZERO);
    f_70003476e4(&c);
    assert(calls==1);
    if (override) expected.x[0]=1;
    assert(!memcmp(&c,&expected,sizeof c));
    assert(!memcmp(actor,actor_after,sizeof actor) && !memcmp(component,component_after,sizeof component) && !memcmp(table,table_after,sizeof table));
    assert(fegetround()==FE_UPWARD && fetestexcept(FE_ALL_EXCEPT)==FE_INEXACT);
}
static void marker(const char *value) {
    char path[4096]; snprintf(path,sizeof path,"%s/coop-native-activity.txt",config.profile);
    FILE *f=fopen(path,"wb"); assert(f); fputs(value,f); fclose(f); marker_state=marker_enabled=0;
}
int main(int argc,char **argv) {
    assert(argc==2 && coop_activity_compiled()==1); config.profile=argv[1];
    reset(); check(0); // missing marker, real callee still runs
    marker("isolated-npc-native-active-policy-v1\r\n"); reset(); check(0);
    marker("isolated-npc-native-active-policy-v1\nextra"); reset(); check(0);
    marker("isolated-npc-native-active-policy-v1\n");
    if (TEST_VERSION!=143) { reset(); check(0); puts("activity: incompatible runtime forwards original"); return 0; }
    reset(); check(1); assert(logs==1);
    reset(); entered.x[30]++; check(0); assert(!reads);
    reset(); mode=11; check(0); assert(!reads);
    reset(); armed=0; check(0); assert(!reads);
    reset(); live=0; check(0);
    reset(); entered.x[0]=0; check(0);
    reset(); now=observed-1; check(0);
    reset(); now=observed+20000000; check(1);
    reset(); now=observed+20000001; check(0);
    reset(); sustained=1; now=observed+30000000; check(1);
    reset(); sustained=1; lease_valid=0; now=observed+30000000; check(0);
    reset(); sustained=1; post_change=8; check(0);
    reset(); put32(actor,0x24,5); check(0);
    reset(); put32(actor,0x28,1u<<17); check(0);
    reset(); put32(actor,0x28,1u<<11); check(0);
    reset(); put64(component,0x18,0); check(0);
    reset(); put64(component,0,MOD_MAIN_BASE); check(0);
    reset(); put64(table,0xf8,0); check(0);
    reset(); bad_read=1; check(0);
    reset(); bad_hash=1; check(0);
    reset(); bad_hash=2; check(0);
    for (int change=1;change<=7;change++) { reset(); post_change=change; check(0); }
    reset(); result=1; check(0);
    reset(); result=2; check(0);
    config.seconds=0; marker("isolated-npc-native-active-policy-v1\n"); reset(); check(0);
    puts("activity: linker forwarding, CPU/FP, marker, ownership, code, retirement and expiry guards passed");
    return 0;
}
'''

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cc',default='C:/msys64/ucrt64/bin/clang.exe')
    args=ap.parse_args()
    output=ROOT/'build/tests';output.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PATH=str(Path(args.cc).parent)+os.pathsep+os.environ.get('PATH',''))
    with tempfile.TemporaryDirectory(prefix='coop-activity-',dir=output) as tmp:
        work=Path(tmp)
        (work/'layout.h').write_text('#define MOD_MAIN_BASE 0x1000000000ull\n')
        (work/'check.c').write_text(HARNESS)
        (work/'native.c').write_text('#include "cpu.h"\nextern void native_predicate(Cpu*);\nvoid f_70003476e4(Cpu *c) { native_predicate(c); }\n')
        common=[args.cc,'-std=gnu11','-O2','-Wall','-Wextra','-Werror','-I',str(work),'-I',str(ROOT/'runtime')]
        for version in (143,121):
            exe=work/f'check-{version}.exe'
            subprocess.run([*common,'-DCOOP_NATIVE_ACTIVITY=1',f'-DTEST_VERSION={version}',str(work/'check.c'),
                str(work/'native.c'),'-fuse-ld=lld','-Wl,--wrap=f_70003476e4','-o',str(exe)],env=env,check=True)
            # Separate marker directory makes the missing-marker case independent of the prior process.
            profile=work/str(version);profile.mkdir()
            subprocess.run([str(exe),str(profile)],env=env,check=True)
        (work/'disabled.c').write_text('#include "coop_activity.c"\nint main(void) { return coop_activity_compiled(); }\n')
        subprocess.run([*common,str(work/'disabled.c'),'-o',str(work/'disabled.exe')],env=env,check=True)
        subprocess.run([str(work/'disabled.exe')],env=env,check=True)

if __name__=='__main__':main()
