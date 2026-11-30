"""Exercise borrowed/owned request isolation and transparent CPU restoration with a stub guest callee."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HARNESS = r'''
#include <assert.h>
#include <stdarg.h>
#include <stdlib.h>
#include "coop_native_probe.c"
const int rt_game_version = 143;
int coop_activity_compiled(void) { return 1; }
static unsigned char arg[0x98], prologue[28];
static uint64_t manager, name_pointer, watcher;
static char name[32] = "Weapon_Sword_101";
static uint64_t stack[3] __attribute__((aligned(16)));
static unsigned char session_stack[0x11000] __attribute__((aligned(16))),session_manager[0xe2];
static unsigned char dispatch_code[0xb4]={8},tls_code[20]={7};
static int local_valid=1,worker_valid=1,stack_valid=1,bad_dispatch,bad_tls;
static int calls, bad_hash;
static unsigned char npc_body[0x160], velocity_code[28] = {1}, update_code[28] = {2};
static unsigned char npc_request[0xd8], consumer_code[28] = {3}, parent_code[28] = {4};
static int target_valid, velocity_calls;
static uint32_t target_generation=3;
static int64_t world_us=8000000;
static uint64_t host_ns=1000000000ull;
static float requested_velocity[3];
static unsigned char npc_model[0xb0], setter_code[36]={5}, getter_code[24]={6};
static int model_valid=1, visibility_calls;
static unsigned retirement_calls;
static int target_retired;
static int retirement_rest_ready;
static int bad_setter_hash,bad_getter_hash;
static int32_t model_actor_id=17;
static float expected_vertical=-.5f;
static Cpu original;
static int range(uint64_t p, uint64_t n, const void *base, size_t size) {
    return n <= size && p >= (uintptr_t)base && p - (uintptr_t)base <= size - n;
}
int mem_guest_readable(uint64_t p, uint64_t n) {
    if ((p==0x2abc0 && n==8) || (p==MOD_MAIN_BASE+0x3633078ull+0x180 && n==8) ||
        (p==MOD_MAIN_BASE+0x2f1554ull && n==0xb4) || (p==MOD_SDK_BASE+0x143c60ull && n==20) ||
        range(p,n,session_manager,sizeof session_manager) || range(p,n,session_stack,sizeof session_stack)) return 1;
    if ((p==MOD_MAIN_BASE+0x1b87b50ull && n<=36) || (p==MOD_MAIN_BASE+0x1b9ce0ull && n<=24) ||
        (p==0x1abd0 && n==4) || range(p,n,npc_model,sizeof npc_model)) return 1;
    return (p == MOD_MAIN_BASE+0x3ad7450ull && n == 8) ||
        (p == MOD_MAIN_BASE+0x599670ull && n == sizeof prologue) ||
        (p == MOD_MAIN_BASE+0x567750ull && n == 28) || (p == MOD_MAIN_BASE+0x2e27b0ull && n == 28) ||
        (p == MOD_MAIN_BASE+0x182eb0ull && n == 28) || (p == MOD_MAIN_BASE+0x182410ull && n == 28) ||
        range(p,n,npc_request,sizeof npc_request) ||
        range(p,n,npc_body,sizeof npc_body) ||
        range(p,n,arg,sizeof arg) || range(p,n,name,sizeof name) || range(p,n,stack,sizeof stack) ||
        range(p,n,&manager,8) || range(p,n,&name_pointer,8) || range(p,n,&watcher,8);
}
int plat_mem_read(uint64_t p, void *dst, size_t n) {
    if (!mem_guest_readable(p,n)) return 0;
    if (p==0x2abc0 || p==MOD_MAIN_BASE+0x3633078ull+0x180) {
        uint64_t v=MOD_MAIN_BASE+(p==0x2abc0 ? 0x3633078ull : 0x2e27b0ull); memcpy(dst,&v,n); return 1;
    }
    if (p==MOD_MAIN_BASE+0x2f1554ull) { memcpy(dst,dispatch_code,n); return 1; }
    if (p==MOD_SDK_BASE+0x143c60ull) { memcpy(dst,tls_code,n); return 1; }
    if (p==MOD_MAIN_BASE+0x1b87b50ull) { memcpy(dst,setter_code,n); return 1; }
    if (p==MOD_MAIN_BASE+0x1b9ce0ull) { memcpy(dst,getter_code,n); return 1; }
    if (p==0x1abd0) { memcpy(dst,&model_actor_id,n); return 1; }
    if (p == MOD_MAIN_BASE+0x3ad7450ull) memcpy(dst,&manager,n);
    else if (p == MOD_MAIN_BASE+0x599670ull) memcpy(dst,prologue,n);
    else if (p == MOD_MAIN_BASE+0x567750ull) memcpy(dst,velocity_code,n);
    else if (p == MOD_MAIN_BASE+0x2e27b0ull) memcpy(dst,update_code,n);
    else if (p == MOD_MAIN_BASE+0x182eb0ull) memcpy(dst,consumer_code,n);
    else if (p == MOD_MAIN_BASE+0x182410ull) memcpy(dst,parent_code,n);
    else memcpy(dst,(const void *)(uintptr_t)p,n);
    return 1;
}
int64_t frame_step_world_us(void) { return world_us; }
uint32_t mem_query(uint64_t at,RtMemoryInfo *out) {
    assert(range(at,1,session_stack,sizeof session_stack));
    *out=(RtMemoryInfo){.base=(uintptr_t)session_stack,.size=sizeof session_stack,
        .state=stack_valid ? 0xb : 5,.perm=3}; return 0;
}
int coop_adapter_local_actor(uint64_t actor,uint32_t *generation,float position[3]) {
    if(!local_valid || actor!=0x2abc0) return 0;
    *generation=target_generation; position[0]=10; position[1]=20; position[2]=30; return 1;
}
int coop_actor_worker_context(const Cpu *c,uint64_t actor,unsigned *worker,uint32_t *tag) {
    *worker=1; *tag=0x10;
    return !worker_valid || actor!=0x2abc0 || c->x[30]!=MOD_MAIN_BASE+0x2f1608;
}
uint64_t plat_now_ns(void) { return host_ns; }
int coop_adapter_npc_probe_body(uint64_t actor, uint64_t *body, uint32_t *generation, int64_t *observed_us) {
    if (!target_valid || (actor!=0xabc0 && actor!=0x1abc0)) return 0;
    *body=(uintptr_t)npc_body; *generation=target_generation; *observed_us=8000000; return 1;
}
int coop_adapter_npc_probe_model(uint64_t actor,uint64_t *model,uint32_t *generation) {
    if (!target_valid || !model_valid || actor!=0x1abc0) return 0;
    *model=(uintptr_t)npc_model; *generation=target_generation; return 1;
}
int coop_adapter_npc_probe_retired(uint64_t actor,uint32_t generation,int32_t id) {
    assert(actor==0x1abc0 && generation==3 && id==model_actor_id); return target_retired;
}
int coop_retirement_try(Cpu *c,CoopRetirement *r) {
    if(r->attempted || !retirement_rest_ready || c->x[0]!=r->actor) return 0;
    assert(c->x[0]==r->actor && r->body==(uintptr_t)npc_body && r->generation==3);
    retirement_calls++; r->attempted=r->accepted=1; r->actor_id=model_actor_id; return 1;
}
void rt_log(const char *fmt, ...) { (void)fmt; }
void rt_fatal(const char *fmt, ...) { (void)fmt; abort(); }
void rt_sha256(const void *p, size_t n, uint8_t out[32]) {
    const uint8_t *probe=p;
    if (n==0xb4 || n==20) {
        static const uint8_t dispatch[32]={0x57,0x6b,0xe9,0x8a,0x75,0xa2,0xaf,0x64,0x38,0xc6,0x1c,0xa4,0xac,0x2a,0x01,0x0d,
            0xe6,0xd8,0xcc,0x68,0xb6,0x2c,0x54,0xb5,0x47,0xc6,0xaf,0xea,0xe9,0xeb,0x57,0x31};
        static const uint8_t tls[32]={0xaf,0xbb,0x8e,0xce,0x9b,0x05,0x50,0x20,0x43,0x7c,0x5a,0xbe,0x71,0x07,0xf9,0xba,
            0xd1,0x0c,0xe6,0x12,0xe3,0xb4,0x03,0xaf,0xbc,0xdc,0x14,0xc4,0x36,0x2e,0x8a,0x86};
        assert(probe[0]==(n==0xb4 ? 8 : 7)); memcpy(out,n==0xb4 ? dispatch : tls,32);
        if(bad_hash || (n==0xb4 && bad_dispatch) || (n==20 && bad_tls)) out[0]^=1; return;
    }
    if (n==36 || n==24) {
        const uint8_t setter[32]={0x57,0x68,0x56,0xdc,0xf0,0x7a,0x2c,0xc0,0x6f,0x32,0xc5,0x55,0x49,0x23,0xd3,0xb8,
            0x41,0xf0,0xf9,0x12,0x41,0x5e,0x30,0x89,0xec,0xea,0xd2,0xeb,0x00,0x79,0x38,0x9a};
        const uint8_t getter[32]={0xa4,0x0b,0x1d,0xc1,0x46,0xb2,0x83,0x7e,0x9d,0x5d,0xd9,0x20,0x11,0x27,0x01,0x3c,
            0x89,0x77,0xc8,0xb3,0x79,0x03,0x53,0x4f,0x41,0x89,0x97,0xd1,0x05,0xe4,0x6f,0x69};
        assert((n==36 && probe[0]==5) || (n==24 && probe[0]==6));
        memcpy(out,n==36 ? setter : getter,32);
        if (bad_hash || (n==36 && bad_setter_hash) || (n==24 && bad_getter_hash)) out[0]^=1;
        return;
    }
    assert(n == 28);
    const uint8_t known[32] = {0xf8,0x23,0x0f,0xd5,0xeb,0xab,0x93,0x91,0x09,0xe4,0x71,0x48,0x55,0x34,0xa3,0x7b,
        0xbb,0xd8,0x60,0x51,0xeb,0xe1,0x80,0xd2,0x64,0x30,0x40,0x9e,0x88,0x31,0x63,0x49};
    const uint8_t velocity_hash[32]={0x98,0x3c,0x1c,0xaf,0xee,0x3d,0xee,0x16,0x34,0xe0,0x57,0xa4,0x79,0x07,0xd9,0xcb,
        0x9e,0xf2,0x66,0x23,0x14,0x62,0xdb,0x66,0xd3,0x62,0x51,0x22,0x73,0x91,0x23,0xa9};
    const uint8_t update_hash[32]={0x94,0x53,0x6d,0xb8,0x69,0xd0,0x79,0x8e,0x6a,0xd3,0xd9,0xf1,0xb3,0x6b,0x09,0x23,
        0x96,0xd0,0x0c,0xc7,0x31,0x4d,0xee,0x10,0x59,0x64,0x10,0xbd,0x7c,0xa5,0xa6,0x56};
    const uint8_t *code=p;
    const uint8_t consumer_hash[32]={0x9b,0x0d,0xc2,0xe4,0x50,0xcb,0xba,0x22,0x9b,0xa6,0xfc,0x43,0x13,0x76,0x6f,0x35,
        0xc5,0xd6,0x1f,0x9c,0x97,0x53,0x9c,0x5f,0x96,0x87,0xa0,0x59,0x78,0x98,0x66,0xed};
    const uint8_t parent_hash[32]={0xd3,0x2d,0x66,0x8a,0x58,0xff,0x87,0x78,0xb8,0x11,0xd6,0x46,0x5a,0x3c,0x33,0x9c,
        0x67,0x4b,0xe4,0x66,0x29,0x25,0xc6,0x68,0x65,0x91,0x4a,0x62,0xf6,0x2f,0x0c,0xec};
    memcpy(out,code[0]==1 ? velocity_hash : code[0]==2 ? update_hash :
               code[0]==3 ? consumer_hash : code[0]==4 ? parent_hash : known,32);
    if (bad_hash) out[0] ^= 1;
}
uint64_t rt_call(Cpu *c, uint64_t fn, int n, ...) {
    va_list ap; va_start(ap,n);
    uint64_t args[8];
    for (int i=0;i<n;i++) args[i]=va_arg(ap,uint64_t);
    va_end(ap);
    if (fn==MOD_MAIN_BASE+0x1b87b50ull) {
        assert(n==2 && args[0]==(uintptr_t)npc_model && args[1]<=1 && c->sp==original.sp);
        npc_model[0x9c]=(unsigned char)args[1]; visibility_calls++;
        uint32_t dirty=0x100000; memcpy(npc_model+0xac,&dirty,4);
        memset(c,0x5a,sizeof *c); fesetround(FE_DOWNWARD); return 0;
    }
    if (fn==MOD_MAIN_BASE+0x567750ull) {
        assert(n==2 && args[0]==(uintptr_t)npc_body && c->sp==original.sp);
        memcpy(requested_velocity,(const void *)(uintptr_t)args[1],sizeof requested_velocity);
        assert(requested_velocity[1]==expected_vertical && requested_velocity[2]==0);
        velocity_calls++;
        coop_native_probe_npc_update(c);
        coop_native_probe_npc_consume(c);
        if (armed>=COOP_NATIVE_PROBE_NPC_CONSUMER_MOTION) memcpy(npc_request+0x44,requested_velocity,12);
        memset(c,0x5a,sizeof *c); fesetround(FE_DOWNWARD); return 0;
    }
    assert(fn == MOD_MAIN_BASE+0x599670ull && n == 8);
    for (int i=0;i<n;i++) {
        if (session_mode()) {
            if(i==1 || i==2) continue;
            assert(args[i]==(i ? 0 : manager)); continue;
        }
        if (armed >= COOP_NATIVE_PROBE_OWNED && (i==1 || i==2)) continue;
        assert(args[i] == (i == 3 ? 0 : original.x[i]));
    }
    if (armed >= COOP_NATIVE_PROBE_OWNED) {
        ProbeCreateArg *prepared=(armed==COOP_NATIVE_PROBE_NPC_CYCLES || armed==COOP_NATIVE_PROBE_NPC_RECONNECT) && attempted==2 ? &second_arg : &owned_arg;
        ProbeBlackboard *bb=prepared==&second_arg ? &second_bb : &owned_bb;
        assert(args[1]==(uintptr_t)&owned_name && args[1]!=original.x[1]);
        assert(args[2]==(uintptr_t)prepared && args[2]!=original.x[2]);
        assert(!strcmp(owned_name,armed >= COOP_NATIVE_PROBE_NPC ? "Npc_Road_001" : "Weapon_Sword_101") && !strcmp(prepared->name,""));
        assert(prepared->position[0]==12 && prepared->position[1]==22 && prepared->position[2]==30);
        assert(prepared->rotation[0]==1 && prepared->rotation[4]==1 && prepared->rotation[8]==1);
        assert(prepared->scale[0]==1 && prepared->scale[1]==1 && prepared->scale[2]==1);
        assert(prepared->transform_flags==7 && prepared->blackboard==bb);
        assert(!prepared->blackboard_60 && !prepared->parent && !prepared->dependent && !prepared->creator &&
               !prepared->creator_rtti && !prepared->instance_heap);
        assert(bb->size==32 && bb->count==0 && bb->params==bb->buffer);
    }
    if(session_mode()) {
        assert(c->sp==original.sp-32);
        uint64_t *outgoing=(uint64_t *)(uintptr_t)c->sp;
        assert(!outgoing[0] && !outgoing[1] && !outgoing[2] && !outgoing[3]);
    } else assert(c->sp == original.sp && stack[1] == 0 && stack[2] == 0);
    calls++;
    coop_native_probe_request(c); // reentry must not create a second request
    memset(c,0x5a,sizeof *c);
    fesetround(FE_DOWNWARD);
    return 1;
}
static void reset(Cpu *c) {
    attempted=0; calls=0; inside=0; bad_hash=0;
    memset(c,0xa5,sizeof *c); memset(arg,0,sizeof arg);
    manager=(uintptr_t)&manager; name_pointer=(uintptr_t)name; arg[0x90]=3;
    c->x[0]=manager; c->x[1]=(uintptr_t)&name_pointer; c->x[2]=(uintptr_t)arg;
    c->x[3]=(uintptr_t)&watcher; for (int i=4;i<8;i++) c->x[i]=0;
    c->x[30]=MOD_MAIN_BASE+0x20a57d8ull; c->sp=(uintptr_t)stack;
    memset(stack,0,sizeof stack);
    original=*c;
}
int main(int argc, char **argv) {
    assert(argc==2);
    Cpu c; reset(&c);
    coop_native_probe_init(argv[1],1,0); coop_native_probe_request(&c); assert(!calls && !armed);
    coop_native_probe_init(argv[1],0,1); assert(!armed);
    coop_native_probe_init(argv[1],1,1); assert(!armed); // missing marker
    char path[4096]; snprintf(path,sizeof path,"%s/coop-native-probe.txt",argv[1]);
    FILE *f=fopen(path,"wb"); assert(f); fputs("isolated-physics-probe-v1\nextra",f); fclose(f);
    coop_native_probe_init(argv[1],1,1); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-physics-probe-v1\r\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,1); assert(!armed); // the runner must write a canonical marker
    f=fopen(path,"wb"); assert(f); fputs("isolated-physics-probe-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,1); assert(armed);
    // An arbitrary/Player producer, stale name, nonzero extra argument, wrong manager or prologue cannot invoke it.
    for (int i=0;i<10;i++) {
        reset(&c);
        if(i==0) c.x[30]++;
        if(i==1) c.x[1]=0;
        if(i==2) arg[0x90]=1;
        if(i==3) c.x[3]=0;
        if(i==4) c.x[5]=1;
        if(i==5) stack[0]=1;
        if(i==6) stack[1]=123;
        if(i==7) stack[2]=123;
        if(i==8) c.x[0]=0;
        if(i==9) bad_hash=1;
        Cpu before=c;
        coop_native_probe_request(&c);
        assert(!calls && !attempted && !memcmp(&c,&before,sizeof c));
    }
    reset(&c);
    stack[0]=0x123400; // bytes above the ABI's one-byte stacked bool are padding
    fesetround(FE_UPWARD);
    coop_native_probe_request(&c);
    assert(calls==1 && attempted && !memcmp(&c,&original,sizeof c));
    assert(fegetround()==FE_UPWARD && arg[0x90]==3 && watcher==0 && stack[0]==0x123400);
    coop_native_probe_request(&c); assert(calls==1);
    armed=0;
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_OWNED); assert(!armed); // a clone marker cannot arm owned mode
    f=fopen(path,"wb"); assert(f); fputs("isolated-physics-owned-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,99); assert(!armed);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_OWNED); assert(armed==COOP_NATIVE_PROBE_OWNED);
    reset(&c);
    float invalid[3]={NAN,20,30}; memcpy(arg,invalid,sizeof invalid);
    coop_native_probe_request(&c); assert(!attempted && !calls);
    float pos[3]={10,20,30}; memcpy(arg,pos,sizeof pos);
    memset(arg+0x58,0x5a,0x38); // source blackboard/dependency pointers must never be inherited
    unsigned char source_before[sizeof arg]; memcpy(source_before,arg,sizeof arg);
    coop_native_probe_request(&c);
    assert(calls==1 && attempted && !memcmp(&c,&original,sizeof c));
    assert(!memcmp(arg,source_before,sizeof arg) && fegetround()==FE_UPWARD);
    ProbeCreateArg retained_arg=owned_arg;
    ProbeBlackboard retained_bb=owned_bb;
    coop_native_probe_request(&c);
    assert(calls==1 && !memcmp(&retained_arg,&owned_arg,sizeof owned_arg) &&
           !memcmp(&retained_bb,&owned_bb,sizeof owned_bb));
    memset(arg,0,sizeof arg); // request data remains alive after the producer's storage is gone
    assert(owned_arg.position[0]==12 && owned_arg.blackboard==&owned_bb && owned_bb.params==owned_bb.buffer);
    armed=0;
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC); assert(!armed); // weapon markers cannot arm NPC creation
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-road-001-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_OWNED); assert(!armed); // NPC marker cannot arm weapon mode
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC); assert(armed==COOP_NATIVE_PROBE_NPC);
    reset(&c); memcpy(arg,pos,sizeof pos);
    coop_native_probe_request(&c);
    assert(calls==1 && attempted && !memcmp(&c,&original,sizeof c) && !strcmp(owned_name,"Npc_Road_001"));
    assert(fegetround()==FE_UPWARD && owned_arg.blackboard==&owned_bb && !owned_arg.creator);
    coop_native_probe_request(&c); assert(calls==1);
    // A creation-only NPC marker cannot enable native movement.
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_MOTION); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-velocity-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_MOTION); assert(armed==4);
    reset(&c); memcpy(arg,pos,sizeof pos);
    coop_native_probe_request(&c); assert(calls==1 && !strcmp(owned_name,"Npc_Road_001"));
    c.x[0]=0xabc0; original=c;
    float falling=-.5f; memcpy(npc_body+0xfc,&falling,4);
    world_us=10000000;
    coop_native_probe_npc_update(&c); assert(!velocity_calls); // no live scoped body
    target_valid=1; bad_hash=1;
    coop_native_probe_npc_update(&c); assert(!velocity_calls && !npc_motion.calls);
    bad_hash=0; world_us=9999999;
    coop_native_probe_npc_update(&c); assert(!velocity_calls); // allow settling first
    world_us=10000000; fesetround(FE_UPWARD);
    coop_native_probe_npc_update(&c);
    assert(velocity_calls==1 && requested_velocity[0]==2 && fegetround()==FE_UPWARD);
    assert(!memcmp(&c,&original,sizeof c));
    coop_native_probe_npc_update(&c); assert(velocity_calls==1); // bounded rate
    int saw_reverse=0;
    for (int i=0;i<70;i++) {
        world_us+=33334; coop_native_probe_npc_update(&c);
        if (requested_velocity[0]==-2) saw_reverse=1;
        assert(!memcmp(&c,&original,sizeof c) && fegetround()==FE_UPWARD);
    }
    assert(saw_reverse && npc_motion.finished && requested_velocity[0]==0 && velocity_calls<=96);
    int finished_calls=velocity_calls;
    world_us+=33334; coop_native_probe_npc_update(&c); assert(velocity_calls==finished_calls);
    memset(&npc_motion,0,sizeof npc_motion); world_us=10000000;
    coop_native_probe_npc_update(&c); target_generation++;
    world_us+=33334; finished_calls=velocity_calls; coop_native_probe_npc_update(&c);
    assert(npc_motion.finished && velocity_calls==finished_calls); // recycled world cannot resume the pulse
    memset(&npc_motion,0,sizeof npc_motion); world_us=10000000;
    coop_native_probe_npc_update(&c); world_us+=250001;
    coop_native_probe_npc_update(&c);
    assert(npc_motion.finished && requested_velocity[0]==0); // continuity failure stops the same live body
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_CONSUMER_MOTION); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-consumer-velocity-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_CONSUMER_MOTION); assert(armed==5);
    reset(&c); memcpy(arg,pos,sizeof pos); coop_native_probe_request(&c); assert(calls==1);
    c.x[0]=0xabc0; original=c; memset(&npc_motion,0,sizeof npc_motion); world_us=10000000;
    uint64_t pending=(uintptr_t)npc_request; memcpy(npc_body+0x60,&pending,8);
    uint32_t pending_flags=0x80; memcpy(npc_request+0xd4,&pending_flags,4);
    coop_native_probe_npc_update(&c); assert(npc_motion.calls==1);
    memset(npc_request+0x44,0,12); // native preparation replaces the early request before consumption
    Cpu consumer=c; consumer.x[0]=pending; consumer.x[1]=(uintptr_t)npc_body; consumer.x[30]=MOD_MAIN_BASE+0x1824f8;
    Cpu consumer_before=consumer;
    int before_consume=velocity_calls;
    consumer.x[30]++; coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume);
    consumer=consumer_before; bad_hash=1;
    coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume);
    bad_hash=0; memset(npc_body+0x60,0,8);
    coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume);
    memcpy(npc_body+0x60,&pending,8); fesetround(FE_UPWARD);
    coop_native_probe_npc_consume(&consumer);
    assert(velocity_calls==before_consume+1 && npc_motion.consumer_calls==1 && !memcmp(&consumer,&consumer_before,sizeof consumer));
    float actual[3]; memcpy(actual,npc_request+0x44,sizeof actual);
    assert(actual[0]==2 && actual[1]==-.5f && fegetround()==FE_UPWARD);
    coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume+1);
    world_us+=100001; coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume+1); // stale command
    world_us=npc_motion.last_us+1; target_generation++;
    coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume+1); // another world
    target_generation--; npc_motion.consumer_calls=96;
    coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume+1); // consumer budget
    npc_motion.consumer_calls=1; npc_motion_busy=1;
    coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume+1); // busy guest phase
    npc_motion_busy=0;
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_PEER_MOTION); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-enet-velocity-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_PEER_MOTION); assert(armed==6);
    reset(&c); memcpy(arg,pos,sizeof pos); coop_native_probe_request(&c);
    c.x[0]=0xabc0; original=c; world_us=10000000; target_generation=3;
    memset(&npc_motion,0,sizeof npc_motion); memset(&npc_peer,0,sizeof npc_peer);
    coop_native_probe_npc_update(&c); assert(requested_velocity[0]==0 && !npc_motion.finished);
    CoopNetSnapshot peer={.negotiated=1,.has_remote=1,.session=11,.peer_player=22,.state_received_ns=host_ns,
                         .remote={.generation=7,.flags=COOP_SAMPLE_PLAYER,.time_ns=100,.velocity={2,0,0}}};
    assert(coop_native_probe_peer_offer(&peer,3,host_ns));
    assert(npc_peer.bound && npc_peer.session==11 && npc_peer.generation==7);
    world_us+=33333; coop_native_probe_npc_update(&c); assert(requested_velocity[0]==2);
    host_ns+=250000000; peer.state_received_ns=host_ns;
    coop_native_probe_peer_offer(&peer,3,host_ns); // repeated sender sample cannot extend the lease
    assert(npc_peer.received_ns!=host_ns);
    world_us+=33333; consumer_before.x[30]=MOD_MAIN_BASE+0x1824f8; consumer=consumer_before;
    expected_vertical=-.75f; memcpy(npc_request+0x48,&expected_vertical,4);
    before_consume=velocity_calls; coop_native_probe_npc_consume(&consumer);
    assert(velocity_calls==before_consume+1 && requested_velocity[0]==0); // stop at consumer, even before actor update
    assert(!memcmp(&consumer,&consumer_before,sizeof consumer) && fegetround()==FE_UPWARD);
    expected_vertical=-.5f; peer.remote.time_ns++; peer.remote.velocity[0]=-2;
    coop_native_probe_peer_offer(&peer,3,host_ns);
    world_us+=33333; coop_native_probe_npc_update(&c); assert(requested_velocity[0]==-2); // same-epoch recovery
    peer.remote.time_ns++; peer.remote.velocity[0]=NAN;
    coop_native_probe_peer_offer(&peer,3,host_ns); assert(!npc_peer.valid);
    peer.remote.velocity[0]=3; coop_native_probe_peer_offer(&peer,3,host_ns); assert(!npc_peer.valid);
    peer.remote.velocity[0]=2; peer.state_received_ns=++host_ns;
    coop_native_probe_peer_offer(&peer,3,host_ns); assert(npc_peer.valid);
    peer.remote.generation++; coop_native_probe_peer_offer(&peer,3,host_ns);
    assert(npc_peer.revoked && !npc_peer.valid);
    peer.remote.generation--; peer.remote.time_ns++; peer.state_received_ns=++host_ns;
    coop_native_probe_peer_offer(&peer,3,host_ns); assert(!npc_peer.valid); // revoked actor cannot be rebound
    world_us+=33333; coop_native_probe_npc_update(&c); assert(requested_velocity[0]==0);
    npc_peer.revoked=0; coop_native_probe_peer_offer(&peer,3,host_ns); assert(npc_peer.valid);
    peer.session++; coop_native_probe_peer_offer(&peer,3,host_ns); assert(npc_peer.revoked);
    npc_peer.revoked=0; peer.session--; coop_native_probe_peer_offer(&peer,4,host_ns); assert(npc_peer.revoked);
    world_us=npc_motion.started_us+8000000;
    coop_native_probe_npc_update(&c); assert(npc_motion.finished && npc_motion.stop_pending && requested_velocity[0]==0);
    coop_native_probe_npc_consume(&consumer);
    assert(!npc_motion.stop_pending && requested_velocity[0]==0);
    before_consume=velocity_calls; world_us+=33333;
    coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume);
    npc_motion.finished=0; npc_motion.consumer_calls=255; npc_motion.last_us=npc_motion.started_us=world_us;
    npc_peer.revoked=0; npc_peer.valid=1; npc_peer.received_ns=host_ns; npc_peer.horizontal[0]=2;
    coop_native_probe_npc_consume(&consumer);
    assert(npc_motion.consumer_calls==256 && npc_motion.finished && requested_velocity[0]==0);
    before_consume=velocity_calls; world_us+=33333;
    coop_native_probe_npc_consume(&consumer); assert(velocity_calls==before_consume); // no call past the final stop budget
    // Figure mode has a distinct marker and retains the same native velocity limits.
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_FIGURE); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-body-figure-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_FIGURE);
    assert(coop_native_probe_figure_enabled() && coop_native_probe_peer_enabled());
    memset(&npc_motion,0,sizeof npc_motion); memset(&npc_peer,0,sizeof npc_peer);
    attempted=1; c.x[0]=0xabc0; world_us=10000000; target_generation=3; target_valid=1;
    memcpy(npc_body+0xfc,&expected_vertical,4); original=c;
    before_consume=velocity_calls; coop_native_probe_npc_update(&c);
    assert(npc_motion.calls==1 && velocity_calls==before_consume+1 && requested_velocity[0]==0);
    peer=(CoopNetSnapshot){.negotiated=1,.has_remote=1,.session=11,.peer_player=22,.state_received_ns=host_ns,
        .remote={.generation=1,.flags=COOP_SAMPLE_PLAYER,.time_ns=500,.velocity={2,0,0}}};
    assert(coop_native_probe_peer_offer(&peer,3,host_ns));
    world_us+=33333; coop_native_probe_npc_update(&c);
    assert(npc_motion.calls==2 && requested_velocity[0]==2);
    npc_peer=(typeof(npc_peer)){.bound=1,.session=11,.player=22,.generation=1};
    npc_motion.generation=3;
    assert(coop_native_probe_peer_matches(11,22,1,3));
    assert(!coop_native_probe_peer_matches(12,22,1,3));
    assert(!coop_native_probe_peer_matches(11,23,1,3));
    assert(!coop_native_probe_peer_matches(11,22,2,3));
    assert(!coop_native_probe_peer_matches(11,22,1,4));
    npc_peer.revoked=1; assert(!coop_native_probe_peer_matches(11,22,1,3));
    npc_peer.revoked=0; npc_motion_busy=1; assert(coop_native_probe_peer_matches(11,22,1,3)==-1);
    npc_motion_busy=0; armed=6; assert(!coop_native_probe_figure_enabled());
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_VISIBILITY); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-native-visibility-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_VISIBILITY); assert(armed==8);
    npc_motion=(typeof(npc_motion)){.actor=0x1abc0,.body=(uintptr_t)npc_body,.generation=3,.calls=1,.last_us=world_us};
    npc_peer=(typeof(npc_peer)){.bound=1};
    memset(&npc_visibility,0,sizeof npc_visibility); npc_model[0x9c]=1;
    c.x[0]=0x1abc0; original=c; before_consume=velocity_calls;
    unsigned char original_body[sizeof npc_body]; memcpy(original_body,npc_body,sizeof npc_body);
    coop_native_probe_figure_publish(3,17,host_ns-250000001);
    coop_native_probe_npc_update(&c); assert(!visibility_calls); // stale representation cannot hide the native actor
    coop_native_probe_figure_publish(4,17,host_ns);
    coop_native_probe_npc_update(&c); assert(!visibility_calls);
    coop_native_probe_figure_publish(3,18,host_ns);
    coop_native_probe_npc_update(&c); assert(!visibility_calls);
    coop_native_probe_figure_publish(3,17,host_ns+1);
    coop_native_probe_npc_update(&c); assert(!visibility_calls);
    coop_native_probe_figure_publish(3,17,host_ns);
    npc_motion_busy=1; coop_native_probe_figure_publish(0,0,0); npc_motion_busy=0;
    assert(npc_visibility.publication_ns==host_ns); // presentation never waits on a native call
    bad_hash=1; coop_native_probe_npc_update(&c); assert(!visibility_calls); bad_hash=0;
    bad_setter_hash=1; coop_native_probe_npc_update(&c); assert(!visibility_calls); bad_setter_hash=0;
    bad_getter_hash=1; coop_native_probe_npc_update(&c); assert(!visibility_calls); bad_getter_hash=0;
    model_valid=0; coop_native_probe_npc_update(&c); assert(!visibility_calls); model_valid=1;
    int saved_round=fegetround();
    coop_native_probe_npc_update(&c);
    assert(visibility_calls==1 && !npc_model[0x9c] && npc_visibility.hidden);
    assert(!memcmp(&c,&original,sizeof c) && fegetround()==saved_round && velocity_calls==before_consume);
    assert(!memcmp(original_body,npc_body,sizeof npc_body));
    coop_native_probe_npc_update(&c); assert(visibility_calls==1); // no repeated hide calls
    coop_native_probe_figure_publish(0,0,0); coop_native_probe_npc_update(&c);
    assert(visibility_calls==2 && npc_model[0x9c]==1 && npc_visibility.done);
    coop_native_probe_figure_publish(3,17,host_ns); coop_native_probe_npc_update(&c);
    assert(visibility_calls==2); // one hide/restore pair only
    memset(&npc_visibility,0,sizeof npc_visibility);
    coop_native_probe_figure_publish(3,17,host_ns); coop_native_probe_npc_update(&c);
    assert(visibility_calls==3 && npc_visibility.hidden);
    model_valid=0; coop_native_probe_npc_update(&c);
    assert(visibility_calls==3 && npc_visibility.done); // no restore through a changed owner/body
    model_valid=1; memset(&npc_visibility,0,sizeof npc_visibility); npc_model[0x9c]=1;
    coop_native_probe_figure_publish(3,17,host_ns); coop_native_probe_npc_update(&c);
    assert(visibility_calls==4 && npc_visibility.hidden);
    npc_peer.revoked=1; coop_native_probe_npc_update(&c);
    assert(visibility_calls==5 && npc_model[0x9c]==1 && npc_visibility.done); // restore even before UI clears its copy
    npc_peer.revoked=0; memset(&npc_visibility,0,sizeof npc_visibility); npc_model[0x9c]=0;
    coop_native_probe_figure_publish(3,17,host_ns); coop_native_probe_npc_update(&c);
    assert(visibility_calls==5 && npc_visibility.done); // do not take over an initially hidden model
    memset(&npc_visibility,0,sizeof npc_visibility); npc_model[0x9c]=1;
    coop_native_probe_figure_publish(3,17,host_ns); coop_native_probe_npc_update(&c);
    assert(visibility_calls==6 && npc_visibility.hidden);
    host_ns+=250000001; coop_native_probe_npc_update(&c);
    assert(visibility_calls==7 && npc_model[0x9c]==1 && npc_visibility.done); // stale publication restores visibility
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_RETIREMENT); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-native-retirement-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_RETIREMENT); assert(armed==9);
    npc_peer.session=11; npc_peer.player=22; npc_peer.generation=1;
    assert(coop_native_probe_peer_matches(11,22,1,3));
    coop_native_probe_npc_update(&c); assert(!retirement_calls); // still moving
    npc_motion.started_us=world_us-8000000;
    npc_motion.finished=1; npc_motion.stop_pending=1;
    coop_native_probe_npc_update(&c); assert(!retirement_calls); // retain a bounded final rest before removal
    world_us+=1000000;
    coop_native_probe_npc_update(&c); assert(!retirement_calls); // core module must independently measure rest
    retirement_rest_ready=1;
    coop_native_probe_npc_update(&c); assert(retirement_calls==1 && npc_retirement.accepted);
    assert(!coop_native_probe_peer_matches(11,22,1,3));
    coop_native_probe_npc_update(&c); assert(retirement_calls==1);
    before_consume=velocity_calls;
    target_valid=0; coop_native_probe_npc_consume(&consumer);
    assert(velocity_calls==before_consume); // an old pending stop cannot touch the retired body
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_CYCLES); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-two-cycles-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_CYCLES); assert(armed==10);
    reset(&c); memcpy(arg,pos,sizeof pos); world_us=10000000; target_valid=1; target_generation=3;
    npc_motion_busy=1; coop_native_probe_request(&c); assert(!calls && !attempted); npc_motion_busy=0;
    coop_native_probe_request(&c); assert(calls==1 && attempted==1);
    ProbeCreateArg first_arg=owned_arg; ProbeBlackboard first_bb=owned_bb;
    coop_native_probe_request(&c); assert(calls==1); // first actor has not retired
    npc_retirement=(CoopRetirement){.actor=0x1abc0,.generation=3,.actor_id=17,.attempted=1};
    coop_native_probe_request(&c); assert(calls==1); // an issued but rejected removal cannot rearm
    npc_retirement.accepted=1; coop_native_probe_request(&c); assert(calls==1); // no cleanup/allocator correlation
    target_retired=1;
    strcpy(name,"Player"); coop_native_probe_request(&c); assert(calls==1);
    strcpy(name,"Weapon_Shield_001");
    coop_native_probe_request(&c); assert(calls==2 && attempted==2 && !npc_motion.calls && !npc_retirement.attempted);
    assert(!memcmp(&owned_arg,&first_arg,sizeof first_arg) && !memcmp(&owned_bb,&first_bb,sizeof first_bb));
    assert(second_arg.blackboard==&second_bb && second_bb.params==second_bb.buffer);
    coop_native_probe_request(&c); assert(calls==2); // no third slot and no reuse
    c.x[0]=0x1abc0; original=c; retirement_rest_ready=0;
    unsigned prior_retirement_calls=retirement_calls; coop_native_probe_npc_update(&c);
    assert(npc_motion.calls==1 && requested_velocity[0]==2);
    for(unsigned i=0;i<70;i++) { world_us+=33334; coop_native_probe_npc_update(&c); }
    assert(npc_motion.finished && !npc_retirement.attempted && retirement_calls==prior_retirement_calls);
    world_us=npc_motion.started_us+3000000;
    coop_native_probe_npc_update(&c); assert(retirement_calls==prior_retirement_calls);
    retirement_rest_ready=1; coop_native_probe_npc_update(&c);
    assert(retirement_calls==prior_retirement_calls+1 && npc_retirement.accepted);
    assert(!memcmp(&c,&original,sizeof c) && fegetround()==saved_round);
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_SESSION); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-session-create-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_SESSION); assert(armed==11);
    reset(&c); npc_motion=(typeof(npc_motion)){0}; npc_peer=(typeof(npc_peer)){0};
    npc_session=(typeof(npc_session)){0}; npc_retirement=(CoopRetirement){0}; npc_visibility=(typeof(npc_visibility)){0};
    coop_native_probe_request(&c); assert(!calls); // mode 11 never accepts an inventory-drop trigger
    manager=(uintptr_t)session_manager; target_valid=0; target_generation=3;
    c.x[0]=0x2abc0; c.x[30]=MOD_MAIN_BASE+0x2f1608; c.sp=(uintptr_t)(session_stack+sizeof session_stack);
    original=c; memset(session_stack,0x4c,sizeof session_stack);
    unsigned char before_stack[sizeof session_stack]; memcpy(before_stack,session_stack,sizeof session_stack);
    CoopNetSnapshot join={.negotiated=1,.has_remote=1,.session=11,.peer_player=22,.state_received_ns=host_ns,
        .remote={.generation=1,.flags=COOP_SAMPLE_PLAYER,.time_ns=42}};
    coop_native_probe_npc_update(&c); assert(!calls); // no peer, no native request
    join.negotiated=0; coop_native_probe_peer_offer(&join,3,host_ns);
    coop_native_probe_npc_update(&c); assert(!calls && !npc_session.present); join.negotiated=1;
    coop_native_probe_peer_offer(&join,3,host_ns); assert(npc_session.present);
    host_ns+=200000001; join.state_received_ns=host_ns;
    coop_native_probe_peer_offer(&join,3,host_ns); // replayed sender sample must not renew creation lease
    coop_native_probe_npc_update(&c); assert(!calls);
    join.remote.time_ns++; coop_native_probe_peer_offer(&join,3,host_ns);
    join.negotiated=0; coop_native_probe_peer_offer(&join,3,host_ns);
    coop_native_probe_npc_update(&c); assert(!calls && !npc_session.present); // canceled before dispatch
    join.negotiated=1; coop_native_probe_peer_offer(&join,3,host_ns);
    coop_native_probe_npc_update(&c); assert(!calls); // cancellation cannot make a replay fresh
    join.remote.time_ns++; join.state_received_ns=++host_ns; coop_native_probe_peer_offer(&join,3,host_ns);
    local_valid=0; coop_native_probe_npc_update(&c); assert(!calls); local_valid=1;
    target_generation=4; coop_native_probe_npc_update(&c); assert(!calls); target_generation=3;
    worker_valid=0; coop_native_probe_npc_update(&c); assert(!calls); worker_valid=1;
    stack_valid=0; coop_native_probe_npc_update(&c); assert(!calls); stack_valid=1;
    bad_hash=1; coop_native_probe_npc_update(&c); assert(!calls); bad_hash=0;
    bad_dispatch=1; coop_native_probe_npc_update(&c); assert(!calls); bad_dispatch=0;
    bad_tls=1; coop_native_probe_npc_update(&c); assert(!calls); bad_tls=0;
    assert(!memcmp(before_stack,session_stack,sizeof session_stack) && !memcmp(&c,&original,sizeof c));
    coop_native_probe_npc_update(&c); assert(calls==1 && npc_session.issued && attempted==1);
    assert(!memcmp(before_stack,session_stack,sizeof session_stack) && !memcmp(&c,&original,sizeof c));
    assert(fegetround()==saved_round);
    coop_native_probe_npc_update(&c); assert(calls==1);
    join.session=12; coop_native_probe_peer_offer(&join,3,host_ns);
    assert(npc_session.revoked && npc_peer.revoked);
    coop_native_probe_npc_update(&c); assert(calls==1); // no automatic storage reuse/rebinding after ownership changes
    target_valid=1; c.x[0]=0x1abc0; original=c;
    npc_motion=(typeof(npc_motion)){.actor=0x1abc0,.body=(uintptr_t)npc_body,.generation=3,
        .calls=1,.finished=1,.started_us=world_us-9000000};
    npc_visibility=(typeof(npc_visibility)){0}; npc_retirement=(CoopRetirement){0};
    unsigned early_leave_retirements=retirement_calls;
    coop_native_probe_npc_update(&c);
    assert(retirement_calls==early_leave_retirements+1 && npc_retirement.accepted);
    assert(!memcmp(&c,&original,sizeof c)); // a leave before first figure publication still retires the body
    armed=0; coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_RECONNECT); assert(!armed);
    f=fopen(path,"wb"); assert(f); fputs("isolated-npc-session-reconnect-v1\n",f); fclose(f);
    coop_native_probe_init(argv[1],1,COOP_NATIVE_PROBE_NPC_RECONNECT); assert(armed==12);
    reset(&c); manager=(uintptr_t)session_manager; target_valid=0; target_retired=0;
    npc_motion=(typeof(npc_motion)){0}; npc_peer=(typeof(npc_peer)){0}; npc_visibility=(typeof(npc_visibility)){0};
    npc_session=(NpcSession){0}; npc_next_session=(NpcSession){0}; npc_previous_session=0; npc_retirement=(CoopRetirement){0};
    c.x[0]=0x2abc0; c.x[30]=MOD_MAIN_BASE+0x2f1608; c.sp=(uintptr_t)(session_stack+sizeof session_stack); original=c;
    join.session=101; join.remote.time_ns=100; join.state_received_ns=host_ns;
    coop_native_probe_peer_offer(&join,3,host_ns); coop_native_probe_npc_update(&c);
    assert(calls==1 && attempted==1 && npc_session.session==101);
    first_arg=owned_arg; first_bb=owned_bb;
    npc_motion=(typeof(npc_motion)){.actor=0x1abc0,.body=(uintptr_t)npc_body,.generation=3,.calls=1,.finished=1};
    join.session=102; join.remote.time_ns=1; join.state_received_ns=++host_ns;
    coop_native_probe_peer_offer(&join,3,host_ns);
    assert(npc_session.revoked && npc_next_session.present && npc_next_session.session==102);
    coop_native_probe_npc_update(&c); assert(calls==1); // the next connection waits for native cleanup
    npc_retirement=(CoopRetirement){.actor=0x1abc0,.generation=3,.actor_id=17,.attempted=1};
    coop_native_probe_npc_update(&c); assert(calls==1 && !npc_session.cleaned);
    npc_retirement.accepted=1; coop_native_probe_npc_update(&c); assert(calls==1 && !npc_session.cleaned);
    target_retired=1; worker_valid=0;
    coop_native_probe_npc_update(&c); assert(calls==1 && npc_session.cleaned); worker_valid=1;
    host_ns+=200000001; coop_native_probe_npc_update(&c); assert(calls==1); // cleanup cannot refresh a stale candidate
    join.state_received_ns=host_ns; coop_native_probe_peer_offer(&join,3,host_ns);
    coop_native_probe_npc_update(&c); assert(calls==1); // a repeated sender sample cannot refresh it either
    join.remote.time_ns++; coop_native_probe_peer_offer(&join,3,host_ns);
    target_generation=4; coop_native_probe_npc_update(&c); assert(calls==1); target_generation=3;
    coop_native_probe_npc_update(&c);
    assert(calls==2 && attempted==2 && npc_session.session==102 && npc_previous_session==101);
    assert(!npc_motion.calls && !npc_peer.bound && !npc_retirement.attempted && !npc_visibility.calls);
    coop_native_probe_figure_publish(3,17,host_ns);
    assert(!npc_visibility.publication_ns); // the second body has not bound yet; no first-actor acknowledgement
    assert(!memcmp(&first_arg,&owned_arg,sizeof first_arg) && !memcmp(&first_bb,&owned_bb,sizeof first_bb));
    assert(second_arg.blackboard==&second_bb && !memcmp(before_stack,session_stack,sizeof session_stack));
    assert(!memcmp(&c,&original,sizeof c) && fegetround()==saved_round);
    CoopNetSnapshot late_peer=join; late_peer.session=101; late_peer.state_received_ns=++host_ns;
    coop_native_probe_peer_offer(&late_peer,3,host_ns);
    late_peer.negotiated=0; coop_native_probe_peer_offer(&late_peer,3,host_ns);
    assert(!npc_session.revoked && !npc_peer.revoked); // old session data/leave cannot revoke the new actor
    model_actor_id=18; cycle_actor_id=18;
    npc_motion=(typeof(npc_motion)){.actor=0x1abc0,.body=(uintptr_t)npc_body,.generation=3,.calls=1,.finished=1,
        .started_us=world_us-9000000};
    coop_native_probe_figure_publish(3,18,host_ns); assert(npc_visibility.publication_ns==host_ns);
    coop_native_probe_figure_publish(3,17,host_ns+1); assert(npc_visibility.publication_ns==host_ns);
    coop_native_probe_figure_publish(4,18,host_ns+1); assert(npc_visibility.publication_ns==host_ns);
    target_valid=1; c.x[0]=0x1abc0; original=c;
    unsigned before_leave=retirement_calls;
    coop_native_probe_npc_update(&c); assert(retirement_calls==before_leave); // a still-connected peer prevents retirement
    join.negotiated=0; coop_native_probe_peer_offer(&join,3,host_ns);
    coop_native_probe_npc_update(&c); assert(retirement_calls==before_leave+1);
    join.negotiated=1; join.session=103; join.state_received_ns=++host_ns; join.remote.time_ns++;
    coop_native_probe_peer_offer(&join,3,host_ns);
    c.x[0]=0x2abc0; original=c; coop_native_probe_npc_update(&c); assert(calls==2); // no third retained slot
    // Sustained commands renew only with fresh input and retain a per-second native-call budget.
    f=fopen(path,"wb");assert(f);fputs("isolated-npc-session-reconnect-v1\n",f);fclose(f);
    char sustained_path[4096];snprintf(sustained_path,sizeof sustained_path,"%s/coop-native-sustained.txt",argv[1]);
    f=fopen(sustained_path,"wb");assert(f);fputs("isolated-npc-sustained-control-v1\r\n",f);fclose(f);
    coop_native_probe_init(argv[1],1,12);assert(!coop_native_probe_sustained_enabled());
    f=fopen(sustained_path,"wb");assert(f);fputs("isolated-npc-sustained-control-v1\n",f);fclose(f);
    coop_native_probe_init(argv[1],1,12);assert(coop_native_probe_sustained_enabled());
    coop_native_probe_init(argv[1],0,12);assert(!coop_native_probe_sustained_enabled());
    reset(&c); armed=12; sustained_armed=1; attempted=1;
    memset(&npc_motion,0,sizeof npc_motion); memset(&npc_visibility,0,sizeof npc_visibility);
    memset(&npc_retirement,0,sizeof npc_retirement); memset(&control_lease,0,sizeof control_lease);
    memset(activity_lease,0,sizeof activity_lease);
    npc_session=(NpcSession){.issued=1,.local_generation=3,.remote_generation=1,.session=11,.player=22};
    npc_peer=(typeof(npc_peer)){.bound=1,.valid=1,.generation=1,.session=11,.player=22,.horizontal={2,0}};
    target_valid=1; target_generation=3; world_us=10000000; c.x[0]=0x1abc0; original=c;
    float down[3]={0,-.5f,0}; memcpy(npc_body+0xf8,down,12); expected_vertical=-.5f;
    uint32_t request_ready=0x80;memcpy(npc_request+0xd4,&request_ready,4);
    for (int i=0;i<1100;i++) {
        host_ns+=33334000; npc_peer.received_ns=host_ns;
        coop_native_probe_npc_update(&c); assert(!npc_motion.finished && requested_velocity[0]==2);
        assert(!memcmp(&c,&original,sizeof c));
        Cpu consume=c;consume.x[0]=(uintptr_t)npc_request;consume.x[1]=(uintptr_t)npc_body;
        consume.x[30]=MOD_MAIN_BASE+0x1824f8;Cpu saved_consume=consume;
        coop_native_probe_npc_consume(&consume);assert(!memcmp(&consume,&saved_consume,sizeof consume));
        world_us+=33334;
    }
    assert(npc_motion.calls>1000 && npc_motion.consumer_calls>1000 &&
        coop_native_probe_activity_lease(0x1abc0,(uintptr_t)npc_body,3,8000000,world_us));
    int before_epoch=velocity_calls;target_generation=4;
    coop_native_probe_npc_update(&c); assert(velocity_calls==before_epoch);target_generation=3;
    for(int i=0;i<40 && !npc_motion.finished;i++) {
        host_ns+=33334000;world_us+=33334;coop_native_probe_npc_update(&c);
    }
    assert(npc_motion.finished && npc_session.revoked && requested_velocity[0]==0);
    assert(coop_native_probe_activity_lease(0x1abc0,(uintptr_t)npc_body,3,8000000,world_us));
    assert(!coop_native_probe_activity_lease(0x1abc0,(uintptr_t)npc_body,3,8000000,control_lease.stop_us+5000001));
    // Refreshing input after expiry cannot revive the retired control lease.
    npc_peer.received_ns=host_ns+1;before_epoch=velocity_calls;
    world_us=control_lease.stop_us+COOP_CONTROL_GRACE_US+1;
    coop_native_probe_npc_update(&c);assert(velocity_calls==before_epoch);
    CoopControlLease lease;
    coop_control_begin(&lease,1000000);
    for (unsigned i=0;i<39;i++) assert(coop_control_produce(&lease,1000000+i,i+1,1));
    assert(!coop_control_produce(&lease,1000039,1000,1));
    assert(coop_control_cleanup(&lease,1000040,1)); // reserved final stop
    assert(!coop_control_cleanup(&lease,1000041,1));
    coop_control_begin(&lease,1000000);
    assert(coop_control_produce(&lease,1000000,10,1));
    for(int64_t time=1033334;time<2000000;time+=33334)
        assert(coop_control_produce(&lease,time,10,1));
    assert(!coop_control_produce(&lease,2000000,11,1)); // duplicate receipt never renewed; expiry is final
    coop_control_begin(&lease,1000000);
    for(int64_t time=1000000;time<301000000;time+=33334)
        assert(coop_control_produce(&lease,time,(uint64_t)time,1));
    assert(!coop_control_produce(&lease,301000000,301000000,1));
    puts("native probes: native guards, CPU/FP restoration, fresh sustained renewal, rate/expiry and epoch rejection passed");
    return 0;
}
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cc', default='C:/msys64/ucrt64/bin/clang.exe')
    args = ap.parse_args()
    output = ROOT / 'build/tests'
    output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PATH=str(Path(args.cc).parent) + os.pathsep + os.environ.get('PATH', ''))
    with tempfile.TemporaryDirectory(prefix='coop-native-probe-', dir=output) as folder:
        work = Path(folder)
        (work / 'layout.h').write_text('#define MOD_MAIN_BASE 0x1000000000ull\n#define MOD_SDK_BASE 0x1010000000ull\n', encoding='utf-8')
        (work / 'check.c').write_text(HARNESS, encoding='utf-8')
        subprocess.run([args.cc, '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-I', str(work), '-I', str(ROOT / 'runtime'), str(work / 'check.c'), '-o', str(work / 'check.exe')],
                       env=env, check=True)
        subprocess.run([str(work / 'check.exe'), str(work)], env=env, check=True)


if __name__ == '__main__':
    main()
