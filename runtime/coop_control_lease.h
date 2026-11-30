// World-time command budgets; ownership and native code checks remain the caller's responsibility.
#pragma once
#include <stdint.h>
#include <string.h>
enum { COOP_CONTROL_LIMIT_US=300000000, COOP_CONTROL_GRACE_US=5000000 };
typedef struct {
    int64_t start_us,last_us,renewed_us,window_us,stop_us;
    uint64_t received_ns;
    unsigned producers,consumers,stopped;
} CoopControlLease;
static inline void coop_control_begin(CoopControlLease *l,int64_t now) {
    memset(l,0,sizeof *l); l->start_us=l->last_us=l->renewed_us=l->window_us=now;
}
static inline void coop_control_stop(CoopControlLease *l,int64_t now) {
    if (!l->stopped) { l->stopped=1; l->stop_us=now; }
}
static inline int coop_control_budget(CoopControlLease *l,int64_t now) {
    if (l->stopped) return 0;
    if (now<l->last_us || now-l->last_us>250000 || now-l->start_us>=COOP_CONTROL_LIMIT_US ||
        now-l->renewed_us>=1000000) { coop_control_stop(l,now); return 0; }
    if (now-l->window_us>=1000000) { l->window_us=now; l->producers=l->consumers=0; }
    // Reserve the fortieth call for a final stop; fresh packets cannot reset this world-time rate budget.
    if (l->producers>=39 || l->consumers>=39) { coop_control_stop(l,now); return 0; }
    return 1;
}
static inline int coop_control_produce(CoopControlLease *l,int64_t now,uint64_t received_ns,int fresh) {
    // Renewal cannot resurrect an expired lease or hide a missing native update.
    if (!coop_control_budget(l,now)) return 0;
    if (fresh && received_ns>l->received_ns) { l->received_ns=received_ns; l->renewed_us=now; }
    l->last_us=now; l->producers++; return 1;
}
static inline int coop_control_consume(CoopControlLease *l,int64_t now) {
    if (now<l->last_us || now-l->last_us>100000 || !coop_control_budget(l,now)) {
        coop_control_stop(l,now); return 0;
    }
    l->consumers++; return 1;
}
static inline int64_t coop_control_activity_until(const CoopControlLease *l) {
    return (l->stopped ? l->stop_us : l->renewed_us)+COOP_CONTROL_GRACE_US;
}
static inline int coop_control_final_stop(CoopControlLease *l,int64_t now,int producer) {
    if (now-l->window_us>=1000000) { l->window_us=now; l->producers=l->consumers=0; }
    unsigned *count=producer ? &l->producers : &l->consumers;
    if (*count>=40) return 0;
    ++*count;
    if (producer) l->last_us=now;
    return 1;
}
static inline int coop_control_cleanup(CoopControlLease *l,int64_t now,int producer) {
    if (!l->stopped || now<l->stop_us || now-l->stop_us>=COOP_CONTROL_GRACE_US ||
        now<l->last_us || now-l->last_us>250000) return 0;
    return coop_control_final_stop(l,now,producer);
}
