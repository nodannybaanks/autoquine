#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define MEM_SIZE 59049
static const char *XLAT2 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static uint32_t enc_tbl[128], mem[MEM_SIZE], snap1[MEM_SIZE];
static uint32_t crazy_t[3][3] = {{1,0,0},{1,0,2},{2,2,1}};

static inline uint32_t crazy(uint32_t x, uint32_t y) {
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) {
        r += crazy_t[y % 3u][x % 3u] * p;
        x /= 3u; y /= 3u; p *= 3u;
    }
    return r;
}

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "Usage: %s <quine.mal> <target_epochs>\n", argv[0]); return 2; }
    int target_ep = atoi(argv[2]);
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT2[i];

    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("fopen"); return 2; }
    fseek(f, 0, SEEK_END); long qlen = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *qbuf = (uint8_t *)malloc((size_t)qlen);
    if ((long)fread(qbuf, 1, (size_t)qlen, f) != qlen) { perror("fread"); return 2; }
    fclose(f);

    int n = 0;
    for (long i = 0; i < qlen; i++) if (!isspace(qbuf[i])) mem[n++] = qbuf[i];
    for (int i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    uint32_t a = 0, c = 0, d = 0;
    uint32_t s1_a = 0, s1_c = 0, s1_d = 0;
    uint64_t step = 0, s1_step = 0;
    int ep = 0, h3a_hit_ep = -1;
    long pos = 0;
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);

    while (ep < target_ep) {
        uint32_t mc = mem[c];
        if (__builtin_expect(mc < 33u || mc > 126u, 0)) {
            fprintf(stderr, "STRICT FAIL NONPRINTABLE_PC c=%u val=%u ep=%d step=%llu\n",
                    c, mc, ep, (unsigned long long)step);
            return 3;
        }
        uint32_t op = (mc + c) % 94u;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5: {
                uint8_t ch = (uint8_t)(a & 255u);
                if (__builtin_expect(ch != qbuf[pos], 0)) {
                    fprintf(stderr, "OUTPUT MISMATCH ep=%d pos=%ld got=0x%02x want=0x%02x\n",
                            ep, pos, ch, qbuf[pos]);
                    return 1;
                }
                if (++pos == qlen) {
                    ep++; pos = 0;
                    if (ep == 1) {
                        memcpy(snap1, mem, sizeof(mem));
                        s1_a = a; s1_c = c; s1_d = d; s1_step = step;
                    } else if (a == s1_a && c == s1_c && d == s1_d && memcmp(mem, snap1, sizeof(mem)) == 0) {
                        if (h3a_hit_ep < 0) {
                            h3a_hit_ep = ep;
                            printf("H3a=TRUE! EXACT 0/59049 FULL-STATE RECURRENCE AT EPOCH %d === EPOCH 1 (period=%d, step=%llu, dstep=%llu, a=%u c=%u d=%u)!\n",
                                   ep, ep - 1, (unsigned long long)step, (unsigned long long)(step - s1_step), a, c, d);
                            fflush(stdout);
                        }
                    }
                    if (ep % 100 == 0 || ep == target_ep) {
                        clock_gettime(CLOCK_MONOTONIC, &t1);
                        double dt = (t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) * 1e-9;
                        printf("  progress: ep=%d/%d steps=%llu elapsed=%.2fs\n", ep, target_ep, (unsigned long long)step, dt);
                        fflush(stdout);
                    }
                }
                break;
            }
            case 23: a = 59048u; break;
            case 39: { uint32_t md = mem[d]; md = md/3u + (md%3u)*19683u; mem[d] = md; a = md; break; }
            case 40: d = mem[d]; break;
            case 62: { uint32_t r = crazy(a, mem[d]); mem[d] = r; a = r; break; }
            case 81: fprintf(stderr, "UNEXPECTED HALT ep=%d step=%llu\n", ep, (unsigned long long)step); return 2;
            default: break;
        }
        uint32_t mc2 = mem[c];
        if (__builtin_expect(mc2 < 33u || mc2 > 126u, 0)) {
            fprintf(stderr, "STRICT FAIL INVALID_ENCRYPTION c=%u val=%u ep=%d step=%llu\n",
                    c, mc2, ep, (unsigned long long)step);
            return 3;
        }
        mem[c] = enc_tbl[mc2];
        c = (c == MEM_SIZE - 1u) ? 0u : c + 1u;
        d = (d == MEM_SIZE - 1u) ? 0u : d + 1u;
        step++;
    }
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double dt = (t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) * 1e-9;
    printf("DONE: %d/%d EXACT EPOCHS (%.2fs, %llu steps, H3a_hit_ep=%d, 0/59049 strict Olmstead 1998)\n",
           ep, target_ep, dt, (unsigned long long)step, h3a_hit_ep);
    free(qbuf);
    return (h3a_hit_ep > 0) ? 0 : 1;
}
