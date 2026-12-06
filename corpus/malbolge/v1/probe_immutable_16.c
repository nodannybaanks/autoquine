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
    fseek(f, 0, SEEK_END); long raw_len = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *raw = malloc((size_t)raw_len);
    if (fread(raw, 1, (size_t)raw_len, f) != (size_t)raw_len) return 1;
    fclose(f);

    long n = 0;
    for (long i = 0; i < raw_len; i++) if (!isspace(raw[i])) mem[n++] = (uint32_t)raw[i];
    for (long i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    /* Test which of the 16 code cells can be made immutable (+94 -> >126) without breaking epoch 1 */
    const int code16[16] = {
        25947, 25975, 26004,
        26123, 26124, 26125, 26135, 26136, 26137, 26146, 26147, 26148, 26149, 26150, 26161, 26162
    };

    /* First reach S_entry */
    uint32_t a=0, c=0, d=0, ea=0, ec=0, ed=0;
    while (!(c >= 25947 && c < 26414)) {
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4: c = mem[d]; break;
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE; d = (d + 1u) % MEM_SIZE;
    }
    ea = a; ec = c; ed = d;
    memcpy(mem_entry, mem, sizeof(mem));

    int can_immut[16] = {0};
    int immut_cnt = 0;
    for (int idx = 0; idx < 16; idx++) {
        memcpy(mem, mem_entry, sizeof(mem));
        mem[code16[idx]] += 94u; /* > 126, same op mod 94, never encrypted! */
        a = ea; c = ec; d = ed;
        size_t pos = 0; int ok = 1; uint64_t steps = 0;
        while (steps < 65000000ULL) {
            steps++;
            uint32_t op = (mem[c] + c) % 94;
            switch (op) {
                case 4: c = mem[d]; break;
                case 5: if ((uint8_t)(a & 0xFFu) != raw[pos++]) { ok = 0; goto end1; } break;
                case 23: a = 59048u; break;
                case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
                case 40: d = mem[d]; break;
                case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
                case 81: goto end1;
                default: break;
            }
            if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
            c = (c + 1u) % MEM_SIZE; d = (d + 1u) % MEM_SIZE;
        }
        ok = 0;
    end1:
        if (ok && pos == (size_t)raw_len) { can_immut[idx] = 1; immut_cnt++; }
    }
    printf("Of 16 irreducible code cells, %d can be made immutable (+94 > 126) without breaking epoch 1:\n", immut_cnt);
    for (int i = 0; i < 16; i++) {
        printf("  cell %d: %s\n", code16[i], can_immut[i] ? "IMMUTABLE_OK" : "NEEDS_XLAT_MUTATION");
    }

    /* Now apply +94 to ALL immutable-OK cells and test 3 exact epochs restoring ONLY the remaining cells! */
    memcpy(mem, mem_entry, sizeof(mem));
    for (int i = 0; i < 16; i++) if (can_immut[i]) mem[code16[i]] += 94u;
    a = ea; c = ec; d = ed;
    int epochs_ok = 0; size_t pos = 0; int mm = 0; uint64_t steps = 0;
    while (steps < 200000000ULL && epochs_ok < 3) {
        steps++;
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4: c = mem[d]; break;
            case 5:
                if ((uint8_t)(a & 0xFFu) != raw[pos]) { mm = 1; goto end3; }
                pos++;
                if (pos == (size_t)raw_len) { epochs_ok++; pos = 0; }
                break;
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 81:
                if (epochs_ok >= 3) goto end3;
                mem[26240] = mem_entry[26240];
                mem[26250] = mem_entry[26250];
                for (int i = 0; i < 16; i++) if (!can_immut[i]) mem[code16[i]] = mem_entry[code16[i]];
                a = ea; c = ec; d = ed;
                continue;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE; d = (d + 1u) % MEM_SIZE;
    }
end3:
    printf("3-epoch test with immutable +94 cells + restoring ONLY %d cells (2 data + %d xlat): epochs_ok=%d mismatch=%s\n",
           2 + (16 - immut_cnt), 16 - immut_cnt, epochs_ok, mm ? "true" : "false");
    free(raw);
    return 0;
}
