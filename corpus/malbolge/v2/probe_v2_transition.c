/* probe_v2_transition.c — Inspect Pass 1->2 transition block (26123..26162) and 18 landing pad hit counts */
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MEM_SIZE 59049
static const char *XLAT2 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static uint32_t enc_tbl[128];
static uint32_t mem[MEM_SIZE], mem_entry[MEM_SIZE];
static uint32_t land_cnt[MEM_SIZE];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT2[i];
    FILE *f = fopen(argv[1], "rb");
    int ch, n = 0;
    while ((ch = fgetc(f)) != EOF) if (!isspace(ch)) mem[n++] = (uint32_t)ch;
    fclose(f);
    for (int i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    uint32_t a=0, c=0, d=0;
    int in_loop = 0;
    uint64_t step = 0;
    printf("=== Pass 1->2 transition trace (c in 26123..26162) ===\n");
    while (1) {
        if (!in_loop && c >= 25947 && c < 26414) {
            in_loop = 1;
            memcpy(mem_entry, mem, sizeof(mem));
        }
        uint32_t op = (mem[c] + c) % 94;
        int trace = (in_loop && c >= 26123 && c <= 26162);
        if (trace && (op == 4 || op == 5 || op == 23 || op == 39 || op == 40 || op == 62 || op == 81)) {
            printf("  step=%llu c=%u d=%u a=%u op=%u mem[d]=%u\n",
                   (unsigned long long)step, c, d, a, op, mem[d]);
        }
        switch (op) {
            case 4:
                if (in_loop) land_cnt[mem[d]]++;
                if (in_loop && mem[d] == 26122) {
                    printf("  --> JUMP TO TRANSITION (26122) from c=%u d=%u a=%u\n", c, d, a);
                }
                c = mem[d];
                break;
            case 5:  break;
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81: goto done;
            default: break;
        }
        if (trace && (op == 39 || op == 40 || op == 62 || op == 4)) {
            printf("      after: a=%u c=%u d=%u\n", a, c, d);
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE; d = (d + 1u) % MEM_SIZE;
        step++;
    }
done:
    printf("\n=== Landing pads hit in loop ===\n");
    int n_pads = 0, n_odd = 0;
    for (int i = 0; i < MEM_SIZE; i++) {
        if (land_cnt[i] > 0) {
            n_pads++;
            if (land_cnt[i] % 2 == 1) n_odd++;
            printf("  pad %5d (r=%2d): hits=%6u (%s) entry=%5u halt=%5u\n",
                   i, i % 94, land_cnt[i], (land_cnt[i] % 2) ? "ODD " : "EVEN",
                   mem_entry[i], mem[i]);
        }
    }
    printf("Total landing pads: %d (odd=%d, even=%d)\n", n_pads, n_odd, n_pads - n_odd);
    return 0;
}
