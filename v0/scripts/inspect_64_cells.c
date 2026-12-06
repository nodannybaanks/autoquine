/* inspect_64_cells.c — Dump all cells that differ between S_entry and S_halt in quine_m281 */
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
static uint32_t loop_exec[MEM_SIZE], loop_write[MEM_SIZE];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

static int xlat_cycle_len(uint32_t v) {
    if (v < 33 || v > 126) return 0;
    uint32_t cur = v;
    for (int k = 1; k <= 94; k++) {
        cur = enc_tbl[cur];
        if (cur == v) return k;
    }
    return -1;
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT1[i];
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("open"); return 1; }
    int ch, n = 0;
    while ((ch = fgetc(f)) != EOF) {
        if (isspace(ch)) continue;
        mem[n++] = (uint32_t)ch;
    }
    fclose(f);
    for (int i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    uint32_t a=0, c=0, d=0;
    uint64_t steps=0;
    int in_loop = 0;

    while (steps < 70000000ULL) {
        steps++;
        if (!in_loop && c >= 25947 && c < 26414) {
            in_loop = 1;
            memcpy(mem_entry, mem, sizeof(mem));
        }
        if (in_loop) loop_exec[c]++;
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5:  break;
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; if (in_loop) loop_write[d]++; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; if (in_loop) loop_write[d]++; break;
            case 68: break;
            case 81: goto done;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE;
        d = (d + 1u) % MEM_SIZE;
    }
done:
    printf("addr,entry_val,halt_val,loop_execs,loop_writes,cycle_len,only_xlat\n");
    int pure_xlat = 0, data_mut = 0;
    for (int i = 0; i < MEM_SIZE; i++) {
        if (mem[i] != mem_entry[i]) {
            int cl = xlat_cycle_len(mem_entry[i]);
            int is_pure = (loop_write[i] == 0);
            if (is_pure) pure_xlat++; else data_mut++;
            printf("%d,%u,%u,%u,%u,%d,%s\n", i, mem_entry[i], mem[i], loop_exec[i], loop_write[i], cl, is_pure ? "true" : "false");
        }
    }
    fprintf(stderr, "SUMMARY: total_diff=%d pure_xlat=%d data_mutated=%d\n", pure_xlat + data_mut, pure_xlat, data_mut);
    return 0;
}
