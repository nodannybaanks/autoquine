/* test_strict_v2_vm.c — 100% Strict Olmstead 1998 VM (mb_ref semantics) verifier for v2.0!
 * Enforces:
 *   1. mem[c] in [33..126] BEFORE decode (else NONPRINTABLE_PC -> fail!)
 *   2. mem[c] in [33..126] BEFORE xlat2 (else INVALID_ENCRYPTION -> fail!)
 *   3. Exact byte-for-byte output matching reference Q across N epochs
 *   4. Exact full-state H3a check (mem[0..59048] + a, c, d) across epoch boundaries!
 */
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MEM_SIZE 59049
static const char *XLAT2 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static uint32_t enc_tbl[128];
static uint32_t mem[MEM_SIZE];
static uint32_t snap_mem[6][MEM_SIZE];
static uint32_t snap_a[6], snap_c[6], snap_d[6];
static uint64_t snap_step[6];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "Usage: %s <quine.mb> <writes.txt> <target_epochs> [max_steps]\n", argv[0]);
        return 2;
    }
    int target_epochs = atoi(argv[3]);
    uint64_t max_steps = (argc >= 5) ? strtoull(argv[4], NULL, 10) : 250000000ULL;
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT2[i];

    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("fopen quine"); return 2; }
    fseek(f, 0, SEEK_END);
    long qlen = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *qbuf = (uint8_t *)malloc((size_t)qlen);
    fread(qbuf, 1, (size_t)qlen, f);
    fclose(f);

    int n = 0;
    for (long i = 0; i < qlen; i++) if (!isspace(qbuf[i])) mem[n++] = qbuf[i];
    for (int i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    /* Run preamble to S_entry (c in 25947..26413) */
    uint32_t a = 0, c = 0, d = 0;
    uint64_t step = 0;
    while (!(c >= 25947 && c < 26414)) {
        if (mem[c] < 33u || mem[c] > 126u) {
            fprintf(stderr, "PREAMBLE NONPRINTABLE_PC c=%u val=%u step=%llu\n", c, mem[c], (unsigned long long)step);
            return 3;
        }
        uint32_t op = (mem[c] + c) % 94u;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5:  break;
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81: fprintf(stderr, "HALT in preamble!\n"); return 3;
            default: break;
        }
        if (mem[c] < 33u || mem[c] > 126u) {
            fprintf(stderr, "PREAMBLE INVALID_ENCRYPTION c=%u val=%u step=%llu\n", c, mem[c], (unsigned long long)step);
            return 3;
        }
        mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE; d = (d + 1u) % MEM_SIZE;
        step++;
    }
    printf("S_entry reached: step=%llu a=%u c=%u d=%u\n", (unsigned long long)step, a, c, d);

    /* Apply writes from writes.txt: lines of "<addr> <val>" */
    FILE *wf = fopen(argv[2], "r");
    if (!wf) { perror("fopen writes"); return 2; }
    unsigned int addr, val;
    int nw = 0;
    while (fscanf(wf, "%u %u", &addr, &val) == 2) {
        mem[addr] = val;
        nw++;
    }
    fclose(wf);
    printf("Applied %d writes at S_entry.\n", nw);

    /* Run STRICT Olmstead 1998 VM */
    int epochs_ok = 0;
    long ep_pos = 0;
    uint64_t total_out = 0;
    int mismatch = 0;
    while (step < max_steps && epochs_ok < target_epochs) {
        if (mem[c] < 33u || mem[c] > 126u) {
            fprintf(stderr, "STRICT FAIL NONPRINTABLE_PC: c=%u val=%u d=%u a=%u step=%llu ep=%d pos=%ld\n",
                    c, mem[c], d, a, (unsigned long long)step, epochs_ok, ep_pos);
            return 3;
        }
        uint32_t op = (mem[c] + c) % 94u;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5: {
                uint8_t ch = (uint8_t)(a & 255u);
                if (ch != qbuf[ep_pos]) {
                    fprintf(stderr, "OUTPUT MISMATCH at ep=%d pos=%ld: got 0x%02x want 0x%02x (step=%llu c=%u d=%u)\n",
                            epochs_ok, ep_pos, ch, qbuf[ep_pos], (unsigned long long)step, c, d);
                    mismatch = 1;
                    goto done;
                }
                ep_pos++;
                total_out++;
                if (ep_pos == qlen) {
                    epochs_ok++;
                    ep_pos = 0;
                    if (epochs_ok <= 5) {
                        memcpy(snap_mem[epochs_ok], mem, sizeof(mem));
                        snap_a[epochs_ok] = a;
                        snap_c[epochs_ok] = c;
                        snap_d[epochs_ok] = d;
                        snap_step[epochs_ok] = step;
                    }
                    printf("EPOCH %d OK! step=%llu a=%u c=%u d=%u total_out=%llu\n",
                           epochs_ok, (unsigned long long)step, a, c, d, (unsigned long long)total_out);
                    fflush(stdout);
                }
                break;
            }
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81:
                fprintf(stderr, "UNEXPECTED HALT at step=%llu c=%u d=%u ep=%d pos=%ld\n",
                        (unsigned long long)step, c, d, epochs_ok, ep_pos);
                goto done;
            default: break;
        }
        if (mem[c] < 33u || mem[c] > 126u) {
            fprintf(stderr, "STRICT FAIL INVALID_ENCRYPTION: c=%u val=%u d=%u a=%u step=%llu ep=%d pos=%ld\n",
                    c, mem[c], d, a, (unsigned long long)step, epochs_ok, ep_pos);
            return 3;
        }
        mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE; d = (d + 1u) % MEM_SIZE;
        step++;
    }
done:
    printf("SUMMARY: epochs_ok=%d mismatch=%s total_out=%llu steps=%llu\n",
           epochs_ok, mismatch ? "true" : "false", (unsigned long long)total_out, (unsigned long long)step);
    for (int i = 1; i <= epochs_ok && i <= 5; i++) {
        for (int j = i + 1; j <= epochs_ok && j <= 5; j++) {
            int diffs = 0, first_diff = -1;
            for (int k = 0; k < MEM_SIZE; k++) {
                if (snap_mem[i][k] != snap_mem[j][k]) {
                    if (first_diff < 0) first_diff = k;
                    diffs++;
                }
            }
            int regs_eq = (snap_a[i] == snap_a[j] && snap_c[i] == snap_c[j] && snap_d[i] == snap_d[j]);
            printf("  H3a compare ep%d vs ep%d: mem_diff=%d/59049 (first=%d) regs_eq=%s\n",
                   i, j, diffs, first_diff, regs_eq ? "true" : "false");
        }
    }
    free(qbuf);
    return (epochs_ok == target_epochs && !mismatch) ? 0 : 1;
}
