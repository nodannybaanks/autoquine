/*
 * probe_minimal_reset.c — Diagnostic ablation probe (NOT a native candidate).
 *
 * Tests what minimal subset of the 64 mutated cells between S_entry and S_halt
 * in quine_53562_m281.mb needs to be restored at HALT so that Epoch 2 and Epoch 3
 * emit the EXACT 53,562 bytes of quine_53562_m281.mb!
 *
 * Modes tested:
 *   0: Restore ONLY registers (A, C, D) -> expect FAIL
 *   1: Restore ONLY the 3 data cells (26211, 26240, 26250) + regs -> test!
 *   2: Restore 3 data cells + 3 loop-phase cells (25947, 25975, 26004) + regs -> test!
 *   3: Restore all 64 mutated cells + regs -> control (must emit 3/3 exact epochs)
 */
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MEM_SIZE 59049
static const char *XLAT1 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static uint32_t enc_tbl[128];
static uint32_t mem[MEM_SIZE], mem_entry[MEM_SIZE];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

static void run_mode(const uint8_t *raw, long raw_len, int mode, const char *label) {
    long n = 0;
    for (long i = 0; i < raw_len; i++) {
        if (!isspace(raw[i])) mem[n++] = (uint32_t)raw[i];
    }
    for (long i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    uint32_t a=0, c=0, d=0, ea=0, ec=0, ed=0;
    int got_entry = 0;
    uint64_t steps = 0;
    int epochs_ok = 0;
    size_t pos = 0;
    int mismatch = 0;
    long first_mismatch_at = -1;

    const int data3[3] = {26211, 26240, 26250};
    const int phase3[3] = {25947, 25975, 26004};

    while (steps < 200000000ULL && epochs_ok < 3) {
        steps++;
        if (!got_entry && c >= 25947 && c < 26414) {
            got_entry = 1; ea = a; ec = c; ed = d;
            memcpy(mem_entry, mem, sizeof(mem));
        }
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5: {
                uint8_t b = (uint8_t)(a & 0xFFu);
                if (!mismatch) {
                    if (b == raw[pos]) {
                        pos++;
                        if (pos == (size_t)raw_len) {
                            epochs_ok++;
                            pos = 0;
                        }
                    } else {
                        mismatch = 1;
                        first_mismatch_at = (long)(epochs_ok * raw_len + pos);
                    }
                }
                break;
            }
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81: {
                if (epochs_ok >= 3 || mismatch) goto done;
                /* Diagnostic restore at HALT */
                if (mode == 1) {
                    for (int k = 0; k < 3; k++) mem[data3[k]] = mem_entry[data3[k]];
                } else if (mode == 2) {
                    for (int k = 0; k < 3; k++) mem[data3[k]] = mem_entry[data3[k]];
                    for (int k = 0; k < 3; k++) mem[phase3[k]] = mem_entry[phase3[k]];
                } else if (mode == 4) {
                    for (int k = 0; k < 3; k++) mem[data3[k]] = mem_entry[data3[k]];
                    for (int k = 0; k < 3; k++) mem[phase3[k]] = mem_entry[phase3[k]];
                    for (int k = 26123; k <= 26162; k++) mem[k] = mem_entry[k];
                } else if (mode == 3) {
                    memcpy(mem, mem_entry, sizeof(mem));
                }
                a = ea; c = ec; d = ed;
                continue; /* jump directly to S_entry */
            }
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE;
        d = (d + 1u) % MEM_SIZE;
    }
done:
    printf("mode=%d (%s): epochs_ok=%d mismatch=%s first_mismatch_at=%ld steps=%llu\n",
           mode, label, epochs_ok, mismatch ? "true" : "false", first_mismatch_at, (unsigned long long)steps);
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT1[i];
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("open"); return 1; }
    fseek(f, 0, SEEK_END);
    long raw_len = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *raw = malloc((size_t)raw_len);
    if (fread(raw, 1, (size_t)raw_len, f) != (size_t)raw_len) return 1;
    fclose(f);

    run_mode(raw, raw_len, 0, "regs_only");
    run_mode(raw, raw_len, 1, "data3_plus_regs");
    run_mode(raw, raw_len, 2, "data3_plus_phase3_plus_regs");
    run_mode(raw, raw_len, 4, "data3_phase3_epilogue40_NO_landing18");
    run_mode(raw, raw_len, 3, "full_64cells_control");
    free(raw);
    return 0;
}
