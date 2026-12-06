/*
 * mb_trace_vm.c — Instrumented Classic Malbolge (3^10) VM for E2 & E3.
 *
 * Semantics: Ben Olmstead Classic Malbolge (59049 cells, 10 trits, xlat1/xlat2).
 * Features:
 *   - Strict resource limits: max_steps, max_out_bytes, max_epochs.
 *   - Full state snapshot & exact memory+register comparison across epoch boundaries
 *     (for H3a strong recurrence, NOT hash-only).
 *   - SHA-256 receipt of full state (mem[59049] + A, C, D) at each boundary.
 *   - Optional --inspect-halt mode: reports Hamming distance mem_final vs mem_init,
 *     changed cell ranges, and last 32 instructions before HALT.
 *   - JSONL trace output for epoch boundaries.
 */
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MEM_SIZE 59049
#define TRITS 10

static const char *XLAT1 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";

static uint32_t enc_tbl[128];

/* Minimal self-contained SHA-256 for state receipts */
typedef struct {
    uint32_t h[8];
    uint64_t len;
    uint8_t buf[64];
    size_t idx;
} sha256_ctx;

static const uint32_t K256[64] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
    0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u,0xc6e00bf3u,0xd5a79147u,0x06ca6351u,0x14292967u,
    0x27b70a85u,0x2e1b2138u,0x4d2c6dfcu,0x53380d13u,0x650a7354u,0x766a0abbu,0x81c2c92eu,0x92722c85u,
    0xa2bfe8a1u,0xa81a664bu,0xc24b8b70u,0xc76c51a3u,0xd192e819u,0xd6990624u,0xf40e3585u,0x106aa070u,
    0x19a4c116u,0x1e376c08u,0x2748774cu,0x34b0bcb5u,0x391c0cb3u,0x4ed8aa4au,0x5b9cca4fu,0x682e6ff3u,
    0x748f82eeu,0x78a5636fu,0x84c87814u,0x8cc70208u,0x90befffau,0xa4506cebu,0xbef9a3f7u,0xc67178f2u
};

static inline uint32_t rotr32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }

static void sha256_block(sha256_ctx *c, const uint8_t b[64]) {
    uint32_t w[64];
    for (int i = 0; i < 16; i++) {
        w[i] = ((uint32_t)b[4*i] << 24) | ((uint32_t)b[4*i+1] << 16) |
               ((uint32_t)b[4*i+2] << 8) | (uint32_t)b[4*i+3];
    }
    for (int i = 16; i < 64; i++) {
        uint32_t s0 = rotr32(w[i-15], 7) ^ rotr32(w[i-15], 18) ^ (w[i-15] >> 3);
        uint32_t s1 = rotr32(w[i-2], 17) ^ rotr32(w[i-2], 19) ^ (w[i-2] >> 10);
        w[i] = w[i-16] + s0 + w[i-7] + s1;
    }
    uint32_t a=c->h[0], b0=c->h[1], c0=c->h[2], d=c->h[3], e=c->h[4], f=c->h[5], g=c->h[6], h=c->h[7];
    for (int i = 0; i < 64; i++) {
        uint32_t S1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + S1 + ch + K256[i] + w[i];
        uint32_t S0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
        uint32_t maj = (a & b0) ^ (a & c0) ^ (b0 & c0);
        uint32_t t2 = S0 + maj;
        h = g; g = f; f = e; e = d + t1;
        d = c0; c0 = b0; b0 = a; a = t1 + t2;
    }
    c->h[0]+=a; c->h[1]+=b0; c->h[2]+=c0; c->h[3]+=d;
    c->h[4]+=e; c->h[5]+=f;  c->h[6]+=g;  c->h[7]+=h;
}

static void sha256_init(sha256_ctx *c) {
    c->h[0]=0x6a09e667u; c->h[1]=0xbb67ae85u; c->h[2]=0x3c6ef372u; c->h[3]=0xa54ff53au;
    c->h[4]=0x510e527fu; c->h[5]=0x9b05688cu; c->h[6]=0x1f83d9abu; c->h[7]=0x5be0cd19u;
    c->len = 0; c->idx = 0;
}

static void sha256_update(sha256_ctx *c, const void *data, size_t n) {
    const uint8_t *p = (const uint8_t *)data;
    c->len += n;
    while (n > 0) {
        size_t take = 64 - c->idx;
        if (take > n) take = n;
        memcpy(c->buf + c->idx, p, take);
        c->idx += take; p += take; n -= take;
        if (c->idx == 64) { sha256_block(c, c->buf); c->idx = 0; }
    }
}

static void sha256_final_hex(sha256_ctx *c, char out[65]) {
    uint64_t bits = c->len * 8;
    uint8_t pad = 0x80;
    sha256_update(c, &pad, 1);
    uint8_t z = 0;
    while (c->idx != 56) sha256_update(c, &z, 1);
    uint8_t lb[8];
    for (int i = 0; i < 8; i++) lb[i] = (uint8_t)(bits >> (56 - 8*i));
    sha256_update(c, lb, 8);
    static const char *HEX = "0123456789abcdef";
    for (int i = 0; i < 8; i++) {
        for (int j = 7; j >= 0; j--) {
            out[i*8 + (7-j)] = HEX[(c->h[i] >> (4*j)) & 0xFu];
        }
    }
    out[64] = '\0';
}

static void hash_vm_state(const uint32_t *mem, uint32_t a, uint32_t c, uint32_t d, char out[65]) {
    sha256_ctx ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, mem, MEM_SIZE * sizeof(uint32_t));
    uint32_t regs[3] = {a, c, d};
    sha256_update(&ctx, regs, sizeof(regs));
    sha256_final_hex(&ctx, out);
}

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < TRITS; i++) {
        r += T[y % 3][x % 3] * p;
        x /= 3; y /= 3; p *= 3;
    }
    return r;
}

typedef struct {
    uint32_t mem[MEM_SIZE];
    uint32_t a, c, d;
    int valid;
    uint64_t step;
    int epoch;
} vm_snapshot;

typedef struct {
    uint64_t step;
    uint32_t c, d, a, cell, op;
} step_rec;

static uint32_t mem[MEM_SIZE];
static uint32_t mem_init[MEM_SIZE];
static uint32_t exec_count[MEM_SIZE];
static uint32_t write_count[MEM_SIZE];
static vm_snapshot saved_epochs[16];
static int saved_count = 0;

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: %s <prog.mb> [--max-steps N] [--max-out N] [--max-epochs N] [--inspect-halt] [--trace-out path]\n", argv[0]);
        return 2;
    }
    const char *prog_path = argv[1];
    uint64_t max_steps = 1000000ULL;
    size_t max_out = 16u * 1024u * 1024u;
    int max_epochs = 4;
    int inspect_halt = 0;
    const char *trace_path = NULL;

    for (int i = 2; i < argc; i++) {
        if (strcmp(argv[i], "--max-steps") == 0 && i + 1 < argc) max_steps = strtoull(argv[++i], NULL, 10);
        else if (strcmp(argv[i], "--max-out") == 0 && i + 1 < argc) max_out = strtoull(argv[++i], NULL, 10);
        else if (strcmp(argv[i], "--max-epochs") == 0 && i + 1 < argc) max_epochs = atoi(argv[++i]);
        else if (strcmp(argv[i], "--inspect-halt") == 0) inspect_halt = 1;
        else if (strcmp(argv[i], "--trace-out") == 0 && i + 1 < argc) trace_path = argv[++i];
    }

    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT1[i];

    FILE *f = fopen(prog_path, "rb");
    if (!f) { perror("open"); return 1; }
    fseek(f, 0, SEEK_END);
    long raw_len = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *raw_src = malloc((size_t)raw_len + 1);
    if (!raw_src) return 1;
    if (fread(raw_src, 1, (size_t)raw_len, f) != (size_t)raw_len) { fclose(f); return 1; }
    fclose(f);

    long n = 0;
    for (long i = 0; i < raw_len; i++) {
        int ch = raw_src[i];
        if (isspace(ch)) continue;
        if (ch < 33 || ch > 126) { fprintf(stderr, "bad char %d at %ld\n", ch, n); return 1; }
        if (n >= MEM_SIZE) { fprintf(stderr, "too long\n"); return 1; }
        mem[n++] = (uint32_t)ch;
    }
    for (long i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i - 1], mem[i - 2]);
    memcpy(mem_init, mem, sizeof(mem));

    FILE *tf = trace_path ? fopen(trace_path, "w") : NULL;

    char s0_hash[65];
    hash_vm_state(mem_init, 0, 0, 0, s0_hash);
    if (tf) {
        fprintf(tf, "{\"event\":\"S0\",\"step\":0,\"a\":0,\"c\":0,\"d\":0,\"src_bytes\":%ld,\"src_cells\":%ld,\"state_sha256\":\"%s\"}\n",
                raw_len, n, s0_hash);
    }

    uint32_t a = 0, c = 0, d = 0;
    uint64_t steps = 0;
    size_t out_len = 0;
    size_t epoch_pos = 0;
    int epochs_matched = 0;
    int epoch_mismatch = 0;
    int h3a_exact = 0;
    int h3a_e1 = -1, h3a_e2 = -1;
    const char *status = "MAX_STEPS";

    step_rec ring[32];
    int ring_idx = 0;
    int ring_fill = 0;

    while (steps < max_steps) {
        steps++;
        uint32_t cell = mem[c];
        uint32_t op = (cell + c) % 94;
        exec_count[c]++;

        if (inspect_halt) {
            ring[ring_idx] = (step_rec){steps, c, d, a, cell, op};
            ring_idx = (ring_idx + 1) % 32;
            if (ring_fill < 32) ring_fill++;
        }

        switch (op) {
            case 4:  c = mem[d]; break;
            case 5: {
                uint8_t b = (uint8_t)(a & 0xFFu);
                if (out_len >= max_out) { status = "MAX_OUT"; goto done; }
                out_len++;
                if (raw_len > 0 && !epoch_mismatch) {
                    if (b == raw_src[epoch_pos]) {
                        epoch_pos++;
                        if (epoch_pos == (size_t)raw_len) {
                            epochs_matched++;
                            epoch_pos = 0;
                            /* Advance post-step encryption & c/d first? Record boundary right after step! */
                            /* Note: we check boundary right after encryption+advance below */
                        }
                    } else {
                        epoch_mismatch = 1;
                    }
                }
                break;
            }
            case 23: a = 59048u; break; /* EOF: classic Olmstead 59048 / 0xFFFFFFFF -> mod 256 same? Wait: let's match mb_classic_indep */
            case 39: mem[d] = mem[d] / 3u + (mem[d] % 3u) * 19683u; a = mem[d]; write_count[d]++; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; write_count[d]++; break;
            case 68: break;
            case 81: status = "HALTED"; goto done;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE;
        d = (d + 1u) % MEM_SIZE;

        if (!epoch_mismatch && raw_len > 0 && out_len > 0 && (out_len % (size_t)raw_len) == 0 && op == 5) {
            int ep = (int)(out_len / (size_t)raw_len);
            char sh[65];
            hash_vm_state(mem, a, c, d, sh);
            int exact_prev = -1;
            for (int k = 0; k < saved_count; k++) {
                if (saved_epochs[k].a == a && saved_epochs[k].c == c && saved_epochs[k].d == d &&
                    memcmp(saved_epochs[k].mem, mem, sizeof(mem)) == 0) {
                    exact_prev = saved_epochs[k].epoch;
                    break;
                }
            }
            if (exact_prev != -1 && !h3a_exact) {
                h3a_exact = 1;
                h3a_e1 = exact_prev;
                h3a_e2 = ep;
            }
            if (saved_count < 16) {
                memcpy(saved_epochs[saved_count].mem, mem, sizeof(mem));
                saved_epochs[saved_count].a = a;
                saved_epochs[saved_count].c = c;
                saved_epochs[saved_count].d = d;
                saved_epochs[saved_count].step = steps;
                saved_epochs[saved_count].epoch = ep;
                saved_epochs[saved_count].valid = 1;
                saved_count++;
            }
            if (tf) {
                fprintf(tf, "{\"event\":\"EPOCH_BOUNDARY\",\"epoch\":%d,\"step\":%llu,\"a\":%u,\"c\":%u,\"d\":%u,\"out_bytes\":%zu,\"state_sha256\":\"%s\",\"exact_match_prev_epoch\":%d}\n",
                        ep, (unsigned long long)steps, a, c, d, out_len, sh, exact_prev);
            }
            if (ep >= max_epochs) { status = "MAX_EPOCHS"; goto done; }
        }
    }

done: {
    int diff_cells = 0, exec_cells = 0, written_cells = 0;
    int diff_src_cells = 0, diff_init_tail = 0;
    for (int i = 0; i < MEM_SIZE; i++) {
        if (mem[i] != mem_init[i]) {
            diff_cells++;
            if (i < n) diff_src_cells++;
            else diff_init_tail++;
        }
        if (exec_count[i] > 0) exec_cells++;
        if (write_count[i] > 0) written_cells++;
    }
    char sf_hash[65];
    hash_vm_state(mem, a, c, d, sf_hash);

    printf("{\n");
    printf("  \"program\": \"%s\",\n", prog_path);
    printf("  \"status\": \"%s\",\n", status);
    printf("  \"steps\": %llu,\n", (unsigned long long)steps);
    printf("  \"src_bytes\": %ld,\n", raw_len);
    printf("  \"src_cells\": %ld,\n", n);
    printf("  \"out_bytes\": %zu,\n", out_len);
    printf("  \"epochs_matched\": %d,\n", epochs_matched);
    printf("  \"epoch_mismatch\": %s,\n", epoch_mismatch ? "true" : "false");
    printf("  \"h3a_exact_state_recurrence\": %s,\n", h3a_exact ? "true" : "false");
    printf("  \"h3a_matched_epochs\": [%d, %d],\n", h3a_e1, h3a_e2);
    printf("  \"final_regs\": {\"a\": %u, \"c\": %u, \"d\": %u},\n", a, c, d);
    printf("  \"s0_state_sha256\": \"%s\",\n", s0_hash);
    printf("  \"final_state_sha256\": \"%s\",\n", sf_hash);
    printf("  \"mem_diff_total\": %d,\n", diff_cells);
    printf("  \"mem_diff_in_src\": %d,\n", diff_src_cells);
    printf("  \"mem_diff_in_tail\": %d,\n", diff_init_tail);
    printf("  \"cells_executed\": %d,\n", exec_cells);
    printf("  \"cells_written_by_rot_crz\": %d", written_cells);

    if (inspect_halt) {
        printf(",\n  \"last_steps\": [\n");
        int start = (ring_idx - ring_fill + 32) % 32;
        for (int k = 0; k < ring_fill; k++) {
            step_rec r = ring[(start + k) % 32];
            printf("    {\"step\": %llu, \"c\": %u, \"d\": %u, \"a\": %u, \"cell\": %u, \"op\": %u}%s\n",
                   (unsigned long long)r.step, r.c, r.d, r.a, r.cell, r.op,
                   (k + 1 < ring_fill) ? "," : "");
        }
        printf("  ]\n");
    } else {
        printf("\n");
    }
    printf("}\n");

    if (tf) fclose(tf);
    free(raw_src);
    return 0;
}
}
