// Preserve the native active-policy branch for the two isolated NPC lifetimes only.
#include "coop_activity.h"

int coop_activity_compiled(void) {
#ifdef COOP_NATIVE_ACTIVITY
    return 1;
#else
    return 0;
#endif
}

#ifdef COOP_NATIVE_ACTIVITY
#include "coop_adapter.h"
#include "coop_native_probe.h"
#include "cfg.h"
#include "host.h"
#include "layout.h"
#include "platform/platform.h"
#include <fenv.h>
#include <stdio.h>
#include <string.h>

extern void __real_f_70003476e4(Cpu *cpu);
static unsigned marker_state, marker_enabled, log_lock;
static struct { uint64_t actor, body; uint32_t generation; int64_t observed_us; } logged[2];

static int read_copy(uint64_t at, void *dst, size_t size) {
    return at>=0x10000 && at<(1ull<<47) && size<=(1ull<<47)-at &&
           mem_guest_readable(at,size) && plat_mem_read(at,dst,size);
}

static uint64_t pointer(uint64_t at) {
    uint64_t value=0;
    read_copy(at,&value,sizeof value);
    return value;
}

static int code_matches(uint64_t at, size_t size, const unsigned char expected[32]) {
    unsigned char bytes[0x428], hash[32];
    if (size>sizeof bytes || !read_copy(at,bytes,size)) return 0;
    rt_sha256(bytes,size,hash);
    return !memcmp(hash,expected,sizeof hash);
}

static int marker_armed(void) {
    unsigned state=__atomic_load_n(&marker_state,__ATOMIC_ACQUIRE);
    if (!state) {
        unsigned zero=0;
        if (!__atomic_compare_exchange_n(&marker_state,&zero,1,0,__ATOMIC_ACQ_REL,__ATOMIC_RELAXED)) return 0;
        const RtConfig *cfg=rt_config();
        char path[PLAT_PATH_MAX*3], value[80];
        const char marker[]="isolated-npc-native-active-policy-v1\n";
        if (cfg && cfg->profile && cfg->seconds>0) {
            int length=snprintf(path,sizeof path,"%s/coop-native-activity.txt",cfg->profile);
            if (length>0 && (size_t)length<sizeof path) {
                FILE *f=fopen(path,"rb");
                if (f) {
                    size_t n=fread(value,1,sizeof value,f);
                    fclose(f);
                    marker_enabled=n==sizeof marker-1 && !memcmp(value,marker,n);
                }
            }
        }
        __atomic_store_n(&marker_state,2,__ATOMIC_RELEASE);
    }
    return __atomic_load_n(&marker_state,__ATOMIC_ACQUIRE)==2 && marker_enabled;
}

static int policy_scope(uint64_t actor, uint64_t component, uint64_t *body_out,
                        uint32_t *generation_out, int64_t *observed_out) {
    uint64_t body, again, components;
    uint32_t generation, rechecked, state, flags;
    int64_t observed, second, now=frame_step_world_us();
    // Whole inspected 1.4.3 predicate and its original call, not a guessed ABI or an instruction patch.
    static const unsigned char policy_hash[32]={
        0x72,0xdb,0x42,0x23,0xaa,0xbe,0xd9,0xe6,0xfb,0x3c,0x64,0xbc,0x14,0x32,0x03,0x85,
        0x8e,0x66,0xd4,0x47,0x31,0x92,0x88,0xa4,0x86,0x28,0x43,0xff,0xb8,0x68,0xcc,0xe3};
    static const unsigned char caller_hash[32]={
        0xef,0x22,0xdd,0x35,0x35,0xfb,0x89,0xfd,0xaa,0x76,0x3b,0xc9,0x04,0x5c,0x0c,0x44,
        0xbc,0x9c,0xd8,0x8b,0x90,0xbb,0x61,0x46,0xc1,0x31,0xf9,0xff,0xc9,0x64,0xe5,0x54};
    if (!coop_adapter_npc_probe_body(actor,&body,&generation,&observed) || observed<=0 ||
        now<observed || (!coop_native_probe_sustained_enabled() && now-observed>20000000) ||
        !read_copy(actor+0x24,&state,4) || state!=4 || !read_copy(actor+0x28,&flags,4) || (flags&0x3f800u)) return 0;
    if (coop_native_probe_sustained_enabled() &&
        !coop_native_probe_activity_lease(actor,body,generation,observed,now)) return 0;
    components=pointer(actor+0x228);
    if (pointer(component+0x18)!=actor || pointer(component)!=MOD_MAIN_BASE+0x366c6c8ull ||
        pointer(components+0xf8)!=component ||
        !code_matches(MOD_MAIN_BASE+0x3476e4ull,0x428,policy_hash) ||
        !code_matches(MOD_MAIN_BASE+0x347470ull,8,caller_hash) ||
        !coop_adapter_npc_probe_body(actor,&again,&rechecked,&second) || again!=body ||
        rechecked!=generation || second!=observed) return 0;
    *body_out=body; *generation_out=generation; *observed_out=observed;
    return 1;
}

static void log_policy(uint64_t actor, uint64_t body, uint32_t generation, int64_t observed) {
    // A busy logger skips evidence only. It never holds up the native worker or changes eligibility.
    if (__atomic_exchange_n(&log_lock,1,__ATOMIC_ACQUIRE)) return;
    int slot=-1;
    for (unsigned i=0;i<2;i++) {
        if (logged[i].actor==actor && logged[i].body==body && logged[i].generation==generation &&
            logged[i].observed_us==observed) { slot=-1; break; }
        if (!logged[i].actor && slot<0) slot=(int)i;
    }
    if (slot>=0) {
        logged[slot].actor=actor; logged[slot].body=body;
        logged[slot].generation=generation; logged[slot].observed_us=observed;
        int32_t id=-1;
        if (read_copy(actor+0x10,&id,4) && coop_native_probe_sustained_enabled())
            rt_log("coop native sustained policy: generation %u, actor id %d, world us %lld; original predicate zero to one, current native activity lease checked",generation,id,(long long)frame_step_world_us());
        else if (id!=-1)
            rt_log("coop native active policy: generation %u, actor id %d, world us %lld, observed us %lld; original predicate zero to one, owned body rechecked, twenty-second limit",
                   generation,id,(long long)frame_step_world_us(),(long long)observed);
    }
    __atomic_store_n(&log_lock,0,__ATOMIC_RELEASE);
}

void __wrap_f_70003476e4(Cpu *cpu) {
    uint64_t actor=0, component=0, body=0, again=0;
    uint32_t generation=0, rechecked=0;
    int64_t observed=0, second=0;
    int eligible=0;
    fenv_t before, after;
    if (rt_game_version==143 && cpu && cpu->x[30]==MOD_MAIN_BASE+0x347478ull &&
        cfg_int("TOTK_COOP_NATIVE_PROBE")==COOP_NATIVE_PROBE_NPC_RECONNECT &&
        coop_native_probe_figure_enabled() && !fegetenv(&before)) {
        if (marker_armed()) {
            component=cpu->x[0]; actor=pointer(component+0x18);
            eligible=policy_scope(actor,component,&body,&generation,&observed);
        }
        if (fesetenv(&before)) rt_fatal("coop active policy: cannot restore original floating-point environment");
    }
    // Always execute the original predicate, preserving its side effects and returned CPU state.
    __real_f_70003476e4(cpu);
    if (eligible && cpu->x[0]==0 && !fegetenv(&after)) {
        if (cfg_int("TOTK_COOP_NATIVE_PROBE")==COOP_NATIVE_PROBE_NPC_RECONNECT &&
            coop_native_probe_figure_enabled() && policy_scope(actor,component,&again,&rechecked,&second) &&
            again==body && rechecked==generation && second==observed) {
            log_policy(actor,body,generation,observed);
            // This native boolean selects the original active branch, including its task-policy bookkeeping.
            // No actor/body flag, transform, task slot, TLS or unrelated sleep reason is written here.
            cpu->x[0]=1;
        }
        if (fesetenv(&after)) rt_fatal("coop active policy: cannot restore native floating-point environment");
    }
}
#endif
