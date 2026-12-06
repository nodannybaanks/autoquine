/* inspect_quine_phases.c — Measure exact memory diffs between S0, S_loop_entry, S_first_out, S_halt */
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MEM_SIZE 59049
static const char *XLAT1 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static uint32_t enc_tbl[128];
static uint32_t mem[MEM_SIZE], mem_s0[MEM_SIZE], mem_entry[MEM_SIZE], mem_out1[MEM_SIZE];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

static void report_diff(const char *label, const uint32_t *m1, const uint32_t *m2, int print_limit) {
    int r0=0, r1=0, r2=0, r3=0, printed=0;
    for (int i = 0; i < MEM_SIZE; i++) {
        if (m1[i] != m2[i]) {
            if (i < 25947) r0++;
            else if (i < 26414) r1++;
            else if (i < 52828) r2++;
            else r3++;
        }
    }
    printf("%s: total=%d [pre(0..25946)=%d, loop(25947..26413)=%d, half2(26414..52827)=%d, tail(52828..59048)=%d]\n",
           label, r0+r1+r2+r3, r0, r1, r2, r3);
    if (print_limit > 0) {
        for (int i = 0; i < MEM_SIZE && printed < print_limit; i++) {
            if (m1[i] != m2[i]) {
                printf("  cell[%d]: %u -> %u\n", i, m1[i], m2[i]);
                printed++;
            }
        }
    }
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
    memcpy(mem_s0, mem, sizeof(mem));

    uint32_t a=0, c=0, d=0;
    uint64_t steps=0, step_entry=0, step_out1=0;
    int got_entry=0, got_out1=0;
    uint32_t ea=0, ec=0, ed=0, oa=0, oc=0, od=0;
    int out_cnt = 0;

    while (steps < 70000000ULL) {
        steps++;
        if (!got_entry && c >= 25947 && c < 26414) {
            got_entry = 1; step_entry = steps; ea=a; ec=c; ed=d;
            memcpy(mem_entry, mem, sizeof(mem));
        }
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5:
                out_cnt++;
                if (!got_out1) {
                    got_out1 = 1; step_out1 = steps; oa=a; oc=c; od=d;
                    memcpy(mem_out1, mem, sizeof(mem));
                }
                break;
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81: goto done;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE;
        d = (d + 1u) % MEM_SIZE;
    }
done:
    printf("entry: step=%llu a=%u c=%u d=%u\n", (unsigned long long)step_entry, ea, ec, ed);
    printf("out1:  step=%llu a=%u c=%u d=%u\n", (unsigned long long)step_out1, oa, oc, od);
    printf("halt:  step=%llu a=%u c=%u d=%u out_cnt=%d\n", (unsigned long long)steps, a, c, d, out_cnt);
    report_diff("S0 -> S_entry", mem_s0, mem_entry, 0);
    report_diff("S0 -> S_halt ", mem_s0, mem, 0);
    report_diff("S_entry -> S_halt", mem_entry, mem, 40);
    report_diff("S_out1  -> S_halt", mem_out1, mem, 0);
    return 0;
}
