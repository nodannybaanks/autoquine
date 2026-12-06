/* inspect_v11_routing.c — Inspect S_entry/S_halt values and access counts around HALT and the 5 target cells */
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
static uint32_t rd_cnt[MEM_SIZE], ex_cnt[MEM_SIZE], wr_cnt[MEM_SIZE];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT1[i];
    FILE *f = fopen(argv[1], "rb");
    int ch, n = 0;
    while ((ch = fgetc(f)) != EOF) if (!isspace(ch)) mem[n++] = (uint32_t)ch;
    fclose(f);
    for (int i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    uint32_t a=0, c=0, d=0;
    int in_loop = 0;
    while (1) {
        if (!in_loop && c >= 25947 && c < 26414) {
            in_loop = 1;
            memcpy(mem_entry, mem, sizeof(mem));
        }
        if (in_loop) ex_cnt[c]++;
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4:  if (in_loop) rd_cnt[d]++; c = mem[d]; break;
            case 5:  break;
            case 23: a = 59048u; break;
            case 39: if (in_loop) { rd_cnt[d]++; wr_cnt[d]++; } mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: if (in_loop) rd_cnt[d]++; d = mem[d]; break;
            case 62: if (in_loop) { rd_cnt[d]++; wr_cnt[d]++; } mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81: goto done;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE; d = (d + 1u) % MEM_SIZE;
    }
done:
    printf("addr  entry_val halt_val  ex_cnt   rd_cnt   wr_cnt\n");
    const int addrs[] = {
        26163, 26185, 26186, 26187, 26188,
        26240, 26241, 26242, 26243,
        26250, 26251, 26252, 26253,
        25947, 25948, 25949, 25950,
        25975, 25976, 25977, 25978,
        26004, 26005, 26006, 26007,
        26408, 26409, 26410
    };
    for (size_t i = 0; i < sizeof(addrs)/sizeof(addrs[0]); i++) {
        int k = addrs[i];
        printf("%5d %9u %8u %8u %8u %8u\n", k, mem_entry[k], mem[k], ex_cnt[k], rd_cnt[k], wr_cnt[k]);
    }
    return 0;
}
