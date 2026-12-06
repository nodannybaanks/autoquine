/*
 * scan_tiny_malbolge.c — Bounded search over all 94*94 = 8,836 2-byte Classic Malbolge programs.
 * Checks for:
 *   1) Any 2-byte native recurrent quine (H3a/H3b)
 *   2) Exact full-state recurrence S(t1)==S(t2) witnesses (emitting & silent)
 * Uses Brent's cycle detection on (A, C, D) + full memcmp verification!
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MEM_SIZE 59049

static const char *XLAT1 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static uint32_t enc_tbl[128];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

typedef struct {
    uint32_t mem[MEM_SIZE];
    uint32_t a, c, d;
} vm_t;

static vm_t v1, v_snap;

static void init_2byte(vm_t *v, uint8_t b0, uint8_t b1) {
    v->mem[0] = b0;
    v->mem[1] = b1;
    for (int i = 2; i < MEM_SIZE; i++) v->mem[i] = crazy(v->mem[i-1], v->mem[i-2]);
    v->a = 0; v->c = 0; v->d = 0;
}

/* Returns: 0=ok, 1=halted, 2=out(byte in *outb) */
static inline int step_vm(vm_t *v, uint8_t *outb) {
    uint32_t op = (v->mem[v->c] + v->c) % 94;
    int ret = 0;
    switch (op) {
        case 4:  v->c = v->mem[v->d]; break;
        case 5:  *outb = (uint8_t)(v->a & 0xFFu); ret = 2; break;
        case 23: v->a = 59048u; break;
        case 39: v->mem[v->d] = v->mem[v->d]/3u + (v->mem[v->d]%3u)*19683u; v->a = v->mem[v->d]; break;
        case 40: v->d = v->mem[v->d]; break;
        case 62: v->mem[v->d] = crazy(v->a, v->mem[v->d]); v->a = v->mem[v->d]; break;
        case 68: break;
        case 81: return 1;
        default: break;
    }
    if (v->mem[v->c] >= 33u && v->mem[v->c] <= 126u) v->mem[v->c] = enc_tbl[v->mem[v->c]];
    v->c = (v->c + 1u) % MEM_SIZE;
    v->d = (v->d + 1u) % MEM_SIZE;
    return ret;
}

int main(void) {
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT1[i];

    int total = 0, halted = 0, exact_cycles = 0, emitting_cycles = 0, silent_cycles = 0, quine_hits = 0;
    int got_emit = 0, got_silent = 0;
    uint8_t emit_b0 = 0, emit_b1 = 0, sil_b0 = 0, sil_b1 = 0;
    int emit_t1 = 0, emit_t2 = 0, emit_out = 0;
    int sil_t1 = 0, sil_t2 = 0;

    /* Budget per candidate: 65536 steps (fast Brent power-of-2 checkpoints) */
    const int MAX_STEPS = 65536;

    for (int b0 = 33; b0 <= 126; b0++) {
        for (int b1 = 33; b1 <= 126; b1++) {
            total++;
            init_2byte(&v1, (uint8_t)b0, (uint8_t)b1);

            int power = 1, lam = 0;
            v_snap = v1;
            int snap_step = 0;
            int out_since_snap = 0;
            int total_out = 0;
            int q_match = 1;
            int q_pos = 0;
            uint8_t q_src[2] = {(uint8_t)b0, (uint8_t)b1};
            int is_halted = 0;
            int cycle_found = 0;

            for (int step = 1; step <= MAX_STEPS; step++) {
                uint8_t ob = 0;
                int r = step_vm(&v1, &ob);
                if (r == 1) { is_halted = 1; break; }
                if (r == 2) {
                    total_out++;
                    out_since_snap++;
                    if (q_match) {
                        if (ob != q_src[q_pos]) q_match = 0;
                        else q_pos = (q_pos + 1) & 1;
                    }
                }
                lam++;
                if (v1.a == v_snap.a && v1.c == v_snap.c && v1.d == v_snap.d &&
                    memcmp(v1.mem, v_snap.mem, sizeof(v1.mem)) == 0) {
                    cycle_found = 1;
                    exact_cycles++;
                    if (out_since_snap > 0) {
                        emitting_cycles++;
                        if (q_match && total_out >= 2) quine_hits++;
                        if (!got_emit && lam <= 2048) {
                            got_emit = 1; emit_b0 = (uint8_t)b0; emit_b1 = (uint8_t)b1;
                            emit_t1 = snap_step; emit_t2 = step; emit_out = out_since_snap;
                        }
                    } else if (total_out == 0) {
                        silent_cycles++;
                        if (!got_silent && lam <= 2048) {
                            got_silent = 1; sil_b0 = (uint8_t)b0; sil_b1 = (uint8_t)b1;
                            sil_t1 = snap_step; sil_t2 = step;
                        }
                    }
                    break;
                }
                if (lam == power) {
                    v_snap = v1;
                    snap_step = step;
                    out_since_snap = 0;
                    power <<= 1;
                    lam = 0;
                }
            }
            if (is_halted) halted++;
            (void)cycle_found;
        }
    }

    printf("{\n");
    printf("  \"space\": \"all_2byte_classic_malbolge\",\n");
    printf("  \"candidates_tested\": %d,\n", total);
    printf("  \"max_steps_per_candidate\": %d,\n", MAX_STEPS);
    printf("  \"halted\": %d,\n", halted);
    printf("  \"exact_full_state_cycles_found\": %d,\n", exact_cycles);
    printf("  \"emitting_exact_cycles\": %d,\n", emitting_cycles);
    printf("  \"silent_exact_cycles\": %d,\n", silent_cycles);
    printf("  \"native_quine_hits\": %d,\n", quine_hits);
    printf("  \"witness_emitting_cycle\": {\"found\": %s, \"bytes\": [%u, %u], \"t1\": %d, \"t2\": %d, \"period\": %d, \"out_per_period\": %d},\n",
           got_emit ? "true" : "false", emit_b0, emit_b1, emit_t1, emit_t2, emit_t2 - emit_t1, emit_out);
    printf("  \"witness_silent_cycle\": {\"found\": %s, \"bytes\": [%u, %u], \"t1\": %d, \"t2\": %d, \"period\": %d}\n",
           got_silent ? "true" : "false", sil_b0, sil_b1, sil_t1, sil_t2, sil_t2 - sil_t1);
    printf("}\n");
    return 0;
}
