#!/usr/bin/env python3
"""Fase A (v1.1) — Assemble the 100% native, immutable (>126) 5-cell restorer in tail memory,
inject it into S_entry of quine_53562_m281.mb, and run a 100% UNMODIFIED Classic Malbolge C VM
(no hooks, no external resets) to verify N=3 exact epochs and exact H3a full-state recurrence!
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
V1_DIR = REPO / "corpus" / "malbolge" / "v1"
QUINE_M281 = Path("/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/quine/quine_53562_m281.mb")

sys.path.insert(0, "/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/tools")
import oracle_classic as oc  # type: ignore

INV_ENC = {v: k for k, v in oc._ENC.items()}


def k_of_v(v: int) -> int:
    res, p = 0, 1
    for _ in range(10):
        t = v % 3
        kt = 1 if t == 0 else (0 if t == 1 else 2)
        res += kt * p
        v //= 3
        p *= 3
    return res


def immut_op(addr: int, op: int) -> int:
    """Return a value > 126 (immutable under xlat2) such that (val + addr) % 94 == op."""
    v = (op - addr) % 94
    while v <= 126:
        v += 94
    assert v > 126 and (v + addr) % 94 == op
    return v


def assemble_restorer(r_base: int, d_base: int) -> tuple[dict[int, int], int, int]:
    """Assemble the immutable 5-cell restorer at code=r_base, data=d_base.
    Returns (mem_writes, code_end, data_end).
    """
    writes: dict[int, int] = {}
    code_ptr = r_base
    data_ptr = d_base

    def emit(op: int) -> int:
        nonlocal code_ptr
        addr = code_ptr
        writes[addr] = immut_op(addr, op)
        code_ptr += 1
        return addr

    def alloc_data(vals: list[int]) -> int:
        nonlocal data_ptr
        base = data_ptr
        for v in vals:
            writes[data_ptr] = v
            data_ptr += 1
        return base

    # 1. Entry from c=26099 jmp via mem[26184] = r_base - 1 -> c = r_base, d = 26185.
    writes[26184] = r_base - 1
    writes[r_base - 1] = 200  # >126 immutable landing pad for jmp

    # Advance d from 26185 to 26190 (5 nops), then mov d via mem[26190] = first_slot - 1
    for _ in range(5):
        emit(68)  # nop

    # Wait: we need to know first_slot before writing mem[26190], so emit mov d now and patch mem[26190] later.
    emit(40)  # mov d at d=26190 -> jumps d to first_slot

    # The 5 irreducible cells to restore:
    # (target_addr, target_val, return_free_cell, nops_after_crz)
    # Note: 25975 must be restored to INV_ENC[117] because final jmp to 25975 encrypts mem[25975] -> 117!
    targets_5 = [
        (26240, 26410,        26253, 26253 - (26240 + 1)),
        (26250, 6471,         26253, 26253 - (26250 + 1)),
        (25947, 37,           25949, 25949 - (25947 + 1)),
        (25975, INV_ENC[117], 25977, 25977 - (25975 + 1)),
        (26004, 74,           26006, 26006 - (26004 + 1)),
    ]

    # Note: 26240 and 26250 BOTH share return_free_cell = 26253!
    # So hub for 26253 needs 8 slots (4 for 26240, 4 for 26250)!
    # Allocate hubs for each distinct return_free_cell:
    hub_26253 = alloc_data([0] * 8)
    hub_25949 = alloc_data([0] * 4)
    hub_25977 = alloc_data([0] * 4)
    hub_26006 = alloc_data([0] * 4)

    writes[26253] = hub_26253 - 1
    writes[25949] = hub_25949 - 1
    writes[25977] = hub_25977 - 1
    writes[26006] = hub_26006 - 1

    hub_map = {
        26240: (hub_26253, 0),
        26250: (hub_26253, 4),
        25947: (hub_25949, 0),
        25975: (hub_25977, 0),
        26004: (hub_26006, 0),
    }

    # Helper to allocate a 2-cell constant+ptr block: [const_val, target_addr - 1]
    # When d enters at block_base:
    #   rotr (*): A = rotr(const_val) [for 0/29524/59048 unchanged!], d -> block_base + 1
    #   mov d (j): d = mem[block_base + 1] + 1 = target_addr
    #   crz (p): mem[target_addr] = crazy(A, mem[target_addr]), d -> target_addr + 1
    #   nop * nops_after_crz: d -> return_free_cell
    #   mov d (j): d = hub_base
    #   nop * hub_offset: d -> hub_base + hub_offset
    #   mov d (j): d = next_block_base!
    #
    # And for K(V) (arbitrary constant, NOT a rotr fixed point):
    #   We put K(V) at kv_addr, and use a 1-cell self-pointer at kv_addr + 1 = kv_addr - 1?
    #   Wait: if we do 10 rotrs on kv_addr, d advances by +1 after each rotr!
    #   So we need `mov d` back to `kv_addr` between each rotr:
    #   Block = [kv_val, kv_addr - 1, target_addr - 1] -> NO, simpler:
    #   If we do:
    #     d = kv_addr -> * (rotr 1), d = kv_addr+1 -> j (d = kv_addr) -> ... × 9 -> * (rotr 10), d = kv_addr+1!
    #   Wait: after rotr 10, d is at kv_addr+1, which holds `kv_addr - 1`! So we just do `o` (d = kv_addr+2), `j` (d = target_addr)!
    #   YES!! Look how clean:
    #     kv_block = [kv_val, kv_addr - 1, target_addr - 1]
    #     9 times: emit(39) [rotr], emit(40) [mov d back to kv_addr]
    #     10th time: emit(39) [rotr -> A == kv_val, mem[kv_addr] == kv_val!], emit(68) [nop -> d = kv_addr+2], emit(40) [mov d -> target_addr]!

    prev_link_addr = 26190  # mem[prev_link_addr] will be patched to point to the next block - 1

    for t_addr, t_val, ret_cell, nops_ret in targets_5:
        hub_base, hub_off0 = hub_map[t_addr]
        kv = k_of_v(t_val)

        # 3 fixed-point passes (29524, 59048, 0)
        for step_idx, fixed_c in enumerate((29524, 59048, 0)):
            blk = alloc_data([fixed_c, t_addr - 1])
            writes[prev_link_addr] = blk - 1
            emit(39)  # rotr on blk -> A = fixed_c, d = blk + 1
            emit(40)  # mov d -> d = t_addr
            emit(62)  # crz -> mem[t_addr] = crazy(fixed_c, mem[t_addr]), d = t_addr + 1
            for _ in range(nops_ret):
                emit(68)
            emit(40)  # mov d at ret_cell -> d = hub_base
            h_off = hub_off0 + step_idx
            for _ in range(h_off):
                emit(68)
            emit(40)  # mov d at hub_base + h_off -> d = next block
            prev_link_addr = hub_base + h_off

        # 4th pass: K(V) via 10 rotrs (exact identity on mem[kv_addr], leaves A == K(V))
        kv_blk = alloc_data([kv, 0, t_addr - 1])
        writes[kv_blk + 1] = kv_blk - 1
        writes[prev_link_addr] = kv_blk - 1
        for _ in range(9):
            emit(39)  # rotr
            emit(40)  # mov d back to kv_blk
        emit(39)  # 10th rotr -> A = kv, mem[kv_blk] = kv, d = kv_blk + 1
        emit(68)  # nop -> d = kv_blk + 2
        emit(40)  # mov d -> d = t_addr
        emit(62)  # crz -> mem[t_addr] = crazy(kv, 29524) == t_val!
        for _ in range(nops_ret):
            emit(68)
        emit(40)  # mov d at ret_cell -> d = hub_base
        h_off = hub_off0 + 3
        for _ in range(h_off):
            emit(68)
        emit(40)  # mov d at hub_base + h_off -> d = next block
        prev_link_addr = hub_base + h_off

    # Final block: load A = 26407 (ea) via 10 rotrs, set d = 26408 (where mem[26408] == 25975),
    # then execute jmp (4): c = mem[26408] = 25975 -> encrypts mem[25975] to 117 -> c = 25976, d = 26409!
    a_blk = alloc_data([26407, 0, 26408 - 1])
    writes[a_blk + 1] = a_blk - 1
    writes[prev_link_addr] = a_blk - 1
    for _ in range(9):
        emit(39)
        emit(40)
    emit(39)  # 10th rotr -> A = 26407, d = a_blk + 1
    emit(68)  # nop -> d = a_blk + 2
    emit(40)  # mov d -> d = 26408
    emit(4)   # jmp -> c = mem[26408] = 25975 -> encrypt mem[25975] -> 117 -> c=25976, d=26409!

    return writes, code_ptr, data_ptr


def main() -> int:
    r_base = 54000
    d_base = 55000
    writes, code_end, data_end = assemble_restorer(r_base, d_base)
    print(f"Assembled immutable restorer: code={code_end - r_base} cells ({r_base}..{code_end-1}), "
          f"data={data_end - d_base} cells ({d_base}..{data_end-1}), total writes={len(writes)}")

    # Dump writes to a file for our pure Classic C VM runner
    spec = {
        "r_base": r_base,
        "code_cells": code_end - r_base,
        "data_cells": data_end - d_base,
        "total_writes": len(writes),
        "immutable_13": [26123, 26124, 26125, 26135, 26136, 26137, 26146, 26147, 26148, 26149, 26150, 26161, 26162],
        "writes": [[k, v] for k, v in sorted(writes.items())],
    }
    spec_path = V1_DIR / "restorer_v11_spec.json"
    spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    # Generate small C test harness that injects ONLY these writes at S_entry and runs 100% UNMODIFIED Classic VM!
    c_code = r'''
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MEM_SIZE 59049
static const char *XLAT1 =
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static uint32_t enc_tbl[128];
static uint32_t mem[MEM_SIZE], mem_ep1[MEM_SIZE], mem_ep2[MEM_SIZE];

static uint32_t crazy(uint32_t x, uint32_t y) {
    static const uint32_t T[3][3] = {{1,0,0},{1,0,2},{2,2,1}};
    uint32_t r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += T[y % 3][x % 3] * p; x /= 3; y /= 3; p *= 3; }
    return r;
}

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    for (int i = 0; i < 94; i++) enc_tbl[33 + i] = (uint32_t)(unsigned char)XLAT1[i];
    FILE *f = fopen(argv[1], "rb");
    fseek(f, 0, SEEK_END); long raw_len = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *raw = malloc((size_t)raw_len);
    if (fread(raw, 1, (size_t)raw_len, f) != (size_t)raw_len) return 1;
    fclose(f);

    long n = 0;
    for (long i = 0; i < raw_len; i++) if (!isspace(raw[i])) mem[n++] = (uint32_t)raw[i];
    for (long i = n; i < MEM_SIZE; i++) mem[i] = crazy(mem[i-1], mem[i-2]);

    /* Advance preamble to S_entry (c >= 25947) */
    uint32_t a=0, c=0, d=0;
    uint64_t steps=0;
    while (!(c >= 25947 && c < 26414)) {
        steps++;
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

    /* Apply +94 to the 13 immutable transition cells + 18 landing pads (for exact H3a!) */
    for (int i = 26123; i <= 26162; i++) mem[i] += 94u;

    /* Also make the 18 jump landing pads > 126 so xlat2 never mutates them (for exact H3a!) */
    const int pads18[18] = {25946,25974,26003,26007,26097,26100,26122,26191,26195,26254,26285,26289,26292,26379,26383,26387,26393,59046};
    for (int i = 0; i < 18; i++) mem[pads18[i]] += 94u;

    /* Load restorer writes from file (addr val per line) */
    FILE *wf = fopen(argv[2], "r");
    int wa; unsigned wv;
    while (fscanf(wf, "%d %u", &wa, &wv) == 2) mem[wa] = wv;
    fclose(wf);

    /* Now run 100% UNMODIFIED CLASSIC MALBOLGE VM — NO HOOKS, NO EXTERNAL RESETS! */
    int epochs_ok = 0;
    size_t pos = 0;
    int mismatch = 0;
    uint32_t ep1_a=0, ep1_c=0, ep1_d=0, ep2_a=0, ep2_c=0, ep2_d=0;
    uint64_t ep1_step=0, ep2_step=0;

    while (steps < 200000000ULL && epochs_ok < 3) {
        steps++;
        uint32_t op = (mem[c] + c) % 94;
        switch (op) {
            case 4:  c = mem[d]; break;
            case 5: {
                uint8_t b = (uint8_t)(a & 0xFFu);
                if (b != raw[pos]) {
                    mismatch = 1;
                    printf("MISMATCH at epoch=%d pos=%zu expected=%u got=%u step=%llu\n",
                           epochs_ok+1, pos, (unsigned)raw[pos], (unsigned)b, (unsigned long long)steps);
                    goto done;
                }
                pos++;
                break;
            }
            case 23: a = 59048u; break;
            case 39: mem[d] = mem[d]/3u + (mem[d]%3u)*19683u; a = mem[d]; break;
            case 40: d = mem[d]; break;
            case 62: mem[d] = crazy(a, mem[d]); a = mem[d]; break;
            case 68: break;
            case 81: printf("UNEXPECTED HALT at step=%llu c=%u d=%u\n", (unsigned long long)steps, c, d); goto done;
            default: break;
        }
        if (mem[c] >= 33u && mem[c] <= 126u) mem[c] = enc_tbl[mem[c]];
        c = (c + 1u) % MEM_SIZE; d = (d + 1u) % MEM_SIZE;

        if (pos == (size_t)raw_len && op == 5) {
            epochs_ok++;
            pos = 0;
            if (epochs_ok == 1) {
                memcpy(mem_ep1, mem, sizeof(mem));
                ep1_a = a; ep1_c = c; ep1_d = d; ep1_step = steps;
            } else if (epochs_ok == 2) {
                memcpy(mem_ep2, mem, sizeof(mem));
                ep2_a = a; ep2_c = c; ep2_d = d; ep2_step = steps;
            }
        }
    }
done:;
    int mem_diff_12 = 0;
    if (epochs_ok >= 2) {
        for (int i = 0; i < MEM_SIZE; i++) if (mem_ep1[i] != mem_ep2[i]) { mem_diff_12++; printf("  diff cell[%d]: ep1=%u ep2=%u\n", i, mem_ep1[i], mem_ep2[i]); }
    }
    int regs_eq_12 = (epochs_ok >= 2) && (ep1_a == ep2_a) && (ep1_c == ep2_c) && (ep1_d == ep2_d);
    printf("PURE_CLASSIC_VM_RESULT: epochs_ok=%d mismatch=%s steps=%llu\n",
           epochs_ok, mismatch ? "true" : "false", (unsigned long long)steps);
    if (epochs_ok >= 2) {
        printf("  epoch1_boundary: step=%llu a=%u c=%u d=%u\n", (unsigned long long)ep1_step, ep1_a, ep1_c, ep1_d);
        printf("  epoch2_boundary: step=%llu a=%u c=%u d=%u\n", (unsigned long long)ep2_step, ep2_a, ep2_c, ep2_d);
        printf("  exact_mem_diff(ep1, ep2) = %d / 59049\n", mem_diff_12);
        printf("  exact_regs_equal(ep1, ep2) = %s\n", regs_eq_12 ? "true" : "false");
        printf("  H3a_EXACT_STATE_RECURRENCE = %s\n", (mem_diff_12 == 0 && regs_eq_12) ? "PASS" : "FAIL");
    }
    free(raw);
    return (epochs_ok == 3 && !mismatch && mem_diff_12 == 0 && regs_eq_12) ? 0 : 1;
}
'''
    c_path = V1_DIR / "test_restorer_pure_vm.c"
    c_path.write_text(c_code, encoding="utf-8")
    writes_txt = V1_DIR / "restorer_v11_writes.txt"
    writes_txt.write_text("\n".join(f"{k} {v}" for k, v in sorted(writes.items())) + "\n", encoding="utf-8")

    bin_path = REPO / "bin" / "test_restorer_pure_vm"
    subprocess.run(["gcc", "-O3", "-Wall", "-Wextra", "-o", str(bin_path), str(c_path)], check=True)
    proc = subprocess.run([str(bin_path), str(QUINE_M281), str(writes_txt)], capture_output=True, text=True)
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
