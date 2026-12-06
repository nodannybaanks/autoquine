/*
 * probe_5cells_reset.c — Verify whether intercepting the single jump into 26123
 * (end of pass 1 over half2) and restoring ONLY 5 cells (26211, 26240, 25947, 25975, 26004)
 * + registers (A, C, D) = S_entry produces N=3 full exact epochs of quine_53562_m281.mb!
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
    for (long i = 0; i < raw_len; i++) if (!isspace(raw[i])) mem[n++] = (uint32_t)raw[i];
    for (long i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    uint32_t a=0, c=0, d=0, ea=0, ec=0, ed=0;
    int got_entry = 0;
    uint64_t steps = 0;
    int epochs_ok = 0, resets = 0;
    size_t pos = 0;
    int mismatch = 0;
    long first_mm = -1;

    const int cells5[5] = {26211, 26240, 25947, 25975, 26004};

    while (steps < 200000000ULL && epochs_ok < 3) {
        steps++;
        if (!got_entry && c >= 25947 && c < 26414) {
            got_entry = 1; ea = a; ec = c; ed = d;
            memcpy(mem_entry, mem, sizeof(mem));
        }
        /* Intercept entry into 26123 (Lutter's one-shot pass1->pass2 reset) */
        if (got_entry && c == 26123) {
            resets++;
            for (int k = 0; k < 5; k++) mem[cells5[k]] = mem_entry[cells5[k]];
            a = ea; c = ec; d = ed;
            continue;
        }
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5: {
                uint8_t b = (uint8_t)(a & 0xFFu);
                if (!mismatch) {
                    if (b == raw[pos]) {
                        pos++;
                        if (pos == (size_t)raw_len) { epochs_ok++; pos = 0; }
                    } else {
                        mismatch = 1;
                        first_mm = (long)(epochs_ok * raw_len + pos);
                    }
                }
                break;
            }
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
    printf("5-cell reset at c==26123: resets=%d epochs_ok=%d mismatch=%s first_mm=%ld steps=%llu\n",
           resets, epochs_ok, mismatch ? "true" : "false", first_mm, (unsigned long long)steps);
    free(raw);
    return 0;
}
