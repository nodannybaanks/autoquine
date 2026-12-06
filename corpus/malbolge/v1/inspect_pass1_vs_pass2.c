/* inspect_pass1_vs_pass2.c — Compare VM state at byte 1 (pass 1 start), byte 26782 (pass 2 start), and HALT */
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MEM_SIZE 59049
static const char *XLAT1 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static uint32_t enc_tbl[128];
static uint32_t mem[MEM_SIZE], m_p1[MEM_SIZE], m_p2[MEM_SIZE];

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
    if (!f) return 1;
    int ch, n = 0;
    while ((ch = fgetc(f)) != EOF) if (!isspace(ch)) mem[n++] = (uint32_t)ch;
    fclose(f);
    for (int i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    uint32_t a=0, c=0, d=0;
    uint64_t steps=0;
    int out_cnt = 0;
    int got_p1 = 0, got_p2 = 0;
    uint32_t p1a=0, p1c=0, p1d=0, p2a=0, p2c=0, p2d=0;
    uint64_t s_p1=0, s_p2=0;

    /* Record 25 steps around the end of pass 1 (out_cnt == 26781) */
    int trace_p1_end = 0;

    while (steps < 70000000ULL) {
        steps++;
        uint32_t op = (mem[c] + c) % 94;
        if (trace_p1_end > 0) {
            printf("  p1_end step=%llu c=%u d=%u a=%u cell=%u op=%u\n",
                   (unsigned long long)steps, c, d, a, mem[c], op);
            trace_p1_end--;
        }
        switch (op) {
            case 4: c = mem[d]; break;
            case 5:
                out_cnt++;
                if (out_cnt == 1 && !got_p1) {
                    got_p1 = 1; s_p1 = steps; p1a=a; p1c=c; p1d=d;
                    memcpy(m_p1, mem, sizeof(mem));
                }
                if (out_cnt == 26781) {
                    printf("=== PASS 1 LAST BYTE EMITTED at step=%llu c=%u d=%u a=%u ===\n",
                           (unsigned long long)steps, c, d, a);
                    trace_p1_end = 25;
                }
                if (out_cnt == 26782 && !got_p2) {
                    got_p2 = 1; s_p2 = steps; p2a=a; p2c=c; p2d=d;
                    memcpy(m_p2, mem, sizeof(mem));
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
    printf("P1 start: step=%llu a=%u c=%u d=%u\n", (unsigned long long)s_p1, p1a, p1c, p1d);
    printf("P2 start: step=%llu a=%u c=%u d=%u\n", (unsigned long long)s_p2, p2a, p2c, p2d);
    printf("HALT:     step=%llu a=%u c=%u d=%u out=%d\n", (unsigned long long)steps, a, c, d, out_cnt);
    int d12 = 0, d2h = 0;
    for (int i = 0; i < MEM_SIZE; i++) {
        if (m_p1[i] != m_p2[i]) d12++;
        if (m_p2[i] != mem[i]) d2h++;
    }
    printf("diff(P1_start, P2_start) = %d cells\n", d12);
    printf("diff(P2_start, HALT)     = %d cells\n", d2h);
    printf("Cells differing between P1_start and P2_start (first 30):\n");
    int pr = 0;
    for (int i = 0; i < MEM_SIZE && pr < 30; i++) {
        if (m_p1[i] != m_p2[i]) {
            printf("  cell[%d]: P1=%u -> P2=%u -> HALT=%u\n", i, m_p1[i], m_p2[i], mem[i]);
            pr++;
        }
    }
    return 0;
}
