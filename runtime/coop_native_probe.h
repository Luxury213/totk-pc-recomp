// Isolated, opt-in native actor experiments; this is not a companion gameplay API.
#pragma once
#include "cpu.h"
#include "coop_net.h"

enum { COOP_NATIVE_PROBE_OFF, COOP_NATIVE_PROBE_CLONE, COOP_NATIVE_PROBE_OWNED, COOP_NATIVE_PROBE_NPC,
       COOP_NATIVE_PROBE_NPC_MOTION, COOP_NATIVE_PROBE_NPC_CONSUMER_MOTION, COOP_NATIVE_PROBE_NPC_PEER_MOTION,
       COOP_NATIVE_PROBE_NPC_FIGURE, COOP_NATIVE_PROBE_NPC_VISIBILITY, COOP_NATIVE_PROBE_NPC_RETIREMENT,
       COOP_NATIVE_PROBE_NPC_CYCLES, COOP_NATIVE_PROBE_NPC_SESSION, COOP_NATIVE_PROBE_NPC_RECONNECT };
void coop_native_probe_init(const char *profile, int timed_run, int mode);
void coop_native_probe_request(Cpu *cpu);
// Called only at the observed native actor-update entry, before its generated prologue.
void coop_native_probe_npc_update(Cpu *cpu);
void coop_native_probe_npc_consume(Cpu *cpu);
// Copies a negotiated peer sample into one bounded diagnostic slot; never reads or writes guest memory.
// Returns one for readiness or two for a sustained-control end notification; no native call is made here.
int coop_native_probe_peer_offer(const CoopNetSnapshot *peer, uint32_t local_generation, uint64_t now_ns);
int coop_native_probe_peer_enabled(void);
int coop_native_probe_figure_enabled(void);
int coop_native_probe_sustained_enabled(void);
int coop_native_probe_sustained_supported(void);
// Copied authorization only; native policy still revalidates live body/metadata/code before and after its callee.
int coop_native_probe_activity_lease(uint64_t actor,uint64_t body,uint32_t generation,int64_t observed_us,int64_t now);
// One bounded publication acknowledgement; no guest memory access or native calls from presentation.
void coop_native_probe_figure_publish(uint32_t generation, int32_t actor_id, uint64_t sample_ns);
// Copied identity comparison only; expiry stops velocity, while a disconnected/changed peer hides the figure.
// Returns 1 for a match, 0 for a mismatch and -1 when the nonblocking copy is temporarily busy.
int coop_native_probe_peer_matches(uint64_t session, uint64_t player, uint32_t remote_generation,
                                   uint32_t local_generation);
