/*
 * probe_irreducible_set.c — Find the EXACT irreducible subset of the 46 cells
 * (3 data + 3 phase + 40 transition) in quine_53562_m281.mb required for 2 exact epochs.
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
static uint32_t mem[MEM_SIZE], mem_s0[MEM_SIZE], mem_entry[MEM_SIZE];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

static int test_without(const uint8_t *raw, long raw_len, const int *cells, int ncells, int skip_idx,
                        const uint32_t *m_halt_base, uint32_t ea, uint32_t ec, uint32_t ed) {
    /* Start directly from HALT state after epoch 1, restore cells\{skip_idx}, check if epoch 2 matches! */
    memcpy(mem, m_halt_base, sizeof(mem));
    for (int i = 0; i < ncells; i++) {
        if (i == skip_idx) continue;
        mem[cells[i]] = mem_entry[cells[i]];
    }
    uint32_t a = ea, c = ec, d = ed;
    size_t pos = 0;
    uint64_t steps = 0;
    while (steps < 65000000ULL) {
        steps++;
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5: {
                uint8_t b = (uint8_t)(a & 0xFFu);
                if (b != raw[pos]) return 0;
                pos++;
                break;
            }
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81: return (pos == (size_t)raw_len) ? 1 : 0;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE;
        d = (d + 1u) % MEM_SIZE;
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT1[i];
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 1;
    fseek(f, 0, SEEK_END);
    long raw_len = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *raw = malloc((size_t)raw_len);
    if (fread(raw, 1, (size_t)raw_len, f) != (size_t)raw_len) return 1;
    fclose(f);

    long n = 0;
    for (long i = 0; i < raw_len; i++) if (!isspace(raw[i])) mem_s0[n++] = (uint32_t)raw[i];
    for (long i = n; i < MEM_SIZE; i++) mem_s0[i] = crazy(mem_s0[i-1], mem_s0[i-2]);

    /* Run epoch 1 to capture mem_entry and mem_halt */
    memcpy(mem, mem_s0, sizeof(mem));
    uint32_t a=0, c=0, d=0, ea=0, ec=0, ed=0;
    int got_entry = 0;
    while (1) {
        if (!got_entry && c >= 25947 && c < 26414) {
            got_entry = 1; ea = a; ec = c; ed = d;
            memcpy(mem_entry, mem, sizeof(mem));
        }
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5:  break;
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81: goto halt_reached;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE;
        d = (d + 1u) % MEM_SIZE;
    }
halt_reached:;
    static uint32_t mem_halt[MEM_SIZE];
    memcpy(mem_halt, mem, sizeof(mem));

    int cells[46];
    int idx = 0;
    cells[idx++] = 26211; cells[idx++] = 26240; cells[idx++] = 26250;
    cells[idx++] = 25947; cells[idx++] = 25975; cells[idx++] = 26004;
    for (int k = 26123; k <= 26162; k++) cells[idx++] = k;

    int required[46], req_n = 0;
    for (int i = 0; i < 46; i++) {
        int ok_without = test_without(raw, raw_len, cells, 46, i, mem_halt, ea, ec, ed);
        if (!ok_without) {
            required[req_n++] = cells[i];
        }
    }
    printf("Irreducible required cells (single-cell ablation from 46): %d / 46\n", req_n);
    for (int i = 0; i < req_n; i++) {
        printf("  req[%d] = cell %d (entry=%u, halt=%u)\n", i, required[i], mem_entry[required[i]], mem_halt[required[i]]);
    }
    /* Verify that restoring ONLY the required subset passes epoch 2! */
    int ok_only_req = test_without(raw, raw_len, required, req_n, -1, mem_halt, ea, ec, ed);
    printf("Epoch 2 exact match restoring ONLY those %d cells: %s\n", req_n, ok_only_req ? "PASS" : "FAIL");
    free(raw);
    return 0;
}
