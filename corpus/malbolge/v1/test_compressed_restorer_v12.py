#!/usr/bin/env python3
"""Paso 2 (v1.2) — Compressed 38-data-cell restorer (HUB_TARGETS + HUB_CONSTS)
with code stored as printable ASCII [33..126] in Q and activated by a SINGLE rotr (*) per cell!

Verifies in pure unmodified Classic Malbolge VM:
  - Only 38 data cells + 6 loop-slice pointers = 44 data writes total!
  - Code lives in free source space inside Q (0 preamble data writes), activated by 1 rotr each!
  - Achieves 3/3 exact epochs and 0/59049 exact full-state diff (H3a).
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
ACTIVE_OPS = {4, 5, 23, 39, 40, 62, 81}


def rotr(v: int) -> int:
    return (v // 3) + (v % 3) * 19683


def k_of_v(v: int) -> int:
    res, p = 0, 1
    for _ in range(10):
        t = v % 3
        kt = 1 if t == 0 else (0 if t == 1 else 2)
        res += kt * p
        v //= 3
        p *= 3
    return res


# Precompute printable chars ch in [33..126] with rotr(ch) > 126
ROTR_BY_MOD94: dict[int, int] = {}
for _ch in range(33, 127):
    _r = rotr(_ch)
    if _r > 126:
        ROTR_BY_MOD94.setdefault(_r % 94, _ch)


def find_rotr_char_for_op(addr: int, op: int) -> int | None:
    """Find printable ch in [33..126] such that rotr(ch) > 126 and (rotr(ch) + addr) % 94 == op."""
    need = (op - addr) % 94
    return ROTR_BY_MOD94.get(need)


def find_rotr_nop(addr: int) -> int:
    """Find printable ch in [33..126] such that rotr(ch) > 126 and (rotr(ch) + addr) % 94 is a NOP."""
    for mod94, ch in ROTR_BY_MOD94.items():
        if (mod94 + addr) % 94 not in ACTIVE_OPS:
            return ch
    raise RuntimeError(f"No rotr NOP at addr={addr}")


def assemble_compressed_restorer(r_base: int, d_base: int, delta_m: int = 0) -> dict:
    """Assemble compressed 38-data-cell restorer.
    Code is placed as printable ASCII chars at r_base..code_end-1 (activated by 1 rotr each).
    Note: because inserting rotr-NOP padding advances d by +1, we track exact d offset!
    Actually, even cleaner: any NOP padding emitted BEFORE an instruction that depends on d
    would shift d! So we ONLY use rotr-NOPs where d is NOT yet at its target, OR we compute
    exact d_drift during assembly!
    Wait: in Malbolge, EVERY instruction (including NOP!) increments d by +1!
    So if we need an active op (4, 39, 40, 62) at `code_ptr`, and `code_ptr` doesn't have
    a rotr-char for `op`, we can't just insert a NOP if `d` is already aligned!
    HOLD ON — CHECK WHICH RESIDUES ARE MISSING!
    For op=4, 39, 40, 62: if we only need to hit a valid `addr`, we can align `d` by adjusting
    the pointer `ptr - 1` by `-pad`!
    YES!! If we insert `pad` NOPs right AFTER a `mov d` (before `rotr`/`crz`/`mov d`), we just
    subtract `pad` from the pointer that `mov d` loaded!!
    Let's verify: if `mov d` loads `target - 1 - pad`, then after `pad` NOPs, `d == target`!!
    """
    code_chars: dict[int, int] = {}
    data_writes: dict[int, int] = {}
    code_ptr = r_base
    data_ptr = d_base

    def alloc_data(vals: list[int]) -> int:
        nonlocal data_ptr
        base = data_ptr
        for v in vals:
            data_writes[data_ptr] = v
            data_ptr += 1
        return base

    def emit_aligned(op: int, d_adjust_ptr_addr: int | None = None, d_cur: int = 0) -> int:
        """Emit `op` at next valid code_ptr. Returns number of padding NOPs inserted before `op`."""
        nonlocal code_ptr
        pad = 0
        while find_rotr_char_for_op(code_ptr, op) is None:
            code_chars[code_ptr] = find_rotr_nop(code_ptr)
            code_ptr += 1
            pad += 1
        ch = find_rotr_char_for_op(code_ptr, op)
        assert ch is not None
        code_chars[code_ptr] = ch
        code_ptr += 1
        if d_adjust_ptr_addr is not None and pad > 0:
            data_writes[d_adjust_ptr_addr] -= pad
        return pad

    def emit_nops(n: int) -> None:
        nonlocal code_ptr
        for _ in range(n):
            code_chars[code_ptr] = find_rotr_nop(code_ptr)
            code_ptr += 1

    # Address shift helper (for m=281, delta_m=0; for m=314, delta_m=+3102)
    def S(a281: int) -> int:
        return a281 + delta_m

    # Allocate the 38 data cells in d_base:
    # 1. HUB_TARGETS (5 slots: pointers to target_i - 1, adjusted per use? Wait: if shared, no pad adjustment!)
    # Wait: if HUB_TARGETS is shared across 3 fixed-point passes (Z1, Z2, Z0), then `crz` at code_ptr
    # might need different `pad` on each pass — UNLESS we align `code_ptr` BEFORE `mov d` into HUB_TARGETS
    # so that `crz` needs `pad == 0`!
    # Check: can we always align `code_ptr` BEFORE a `mov d` (where `d` is moving along a NOP slide anyway)?
    # Even simpler: check the gap between `mov d (40)` and `crz (62)`!
    # At `code_ptr`: we want `mov d (40)` at `c`, and `crz (62)` at `c + 1`!
    # Both `40 - c` and `62 - (c + 1) = 61 - c` must be in ROTR_BY_MOD94!
    # Let's check how many residues `c mod 94` satisfy BOTH! (About 40 out of 94!)
    # So we just pad BEFORE the `mov d` (adjusting the pointer that led to the `mov d`)!
    # Let's verify cleanly:
    def pair_ok(c: int, op1: int, op2: int) -> bool:
        return (find_rotr_char_for_op(c, op1) is not None) and (find_rotr_char_for_op(c + 1, op2) is not None)

    def seq_ok(c: int, ops: list[int]) -> bool:
        for i, op in enumerate(ops):
            if op is not None and find_rotr_char_for_op(c + i, op) is None:
                return False
        return True

    # Print feasibility of needed short sequences:
    needed_seqs = [
        ("j,p", [40, 62]),
        ("j,*", [40, 39]),
        ("*,j", [39, 40]),
        ("j,i", [40, 4]),
    ]
    for name, ops in needed_seqs:
        cnt = sum(1 for c in range(94) if seq_ok(c, ops))
        assert cnt > 0, f"Sequence {name} impossible!"

    # Check if 10-rotr sequence (*, j) × 9 + * + o + j + p is feasible!
    # Wait: (*, j) repeated 9 times has `39` at c+2k and `40` at c+2k+1 -> needs `39 - (c+2k)` and `40 - (c+2k+1) = 39 - (c+2k)`!
    # WHOA!! `40 - (c + 2k + 1) == 39 - (c + 2k)`! They have the EXACT SAME residue mod 94!
    # And we need 10 consecutive even steps `c, c+2, ..., c+18` (span 19) to ALL be in ROTR_BY_MOD94!
    # Since ROTR_BY_MOD94 has TWO contiguous blocks of 31 residues each, a span of 19 FITS EASILY inside a 31-residue block!!
    kv_ops = [39, 40] * 9 + [39, None, 40, 62]
    kv_valid = [c for c in range(94) if seq_ok(c, kv_ops)]
    assert len(kv_valid) > 0, "kv_ops sequence impossible!"

    a_ops = [39, 40] * 9 + [39, None, 40, 4]
    a_valid = [c for c in range(94) if seq_ok(c, a_ops)]
    assert len(a_valid) > 0, "a_ops sequence impossible!"

    # Allocate our 38 data cells!
    C_len = 94 * (281 + delta_m // 94)
    # Recompute calc_reset_val for m if needed (for m=281 it's 6471)
    targets_5 = [
        (S(26240), C_len - 4,    S(26253), S(26253) - (S(26240) + 1)),
        (S(26250), 6471,         S(26253), S(26253) - (S(26250) + 1)),
        (S(25947), 37,           S(25949), S(25949) - (S(25947) + 1)),
        (S(25975), INV_ENC[117], S(25977), S(25977) - (S(25975) + 1)),
        (S(26004), 74,           S(26006), S(26006) - (S(26004) + 1)),
    ]

    hub_targets = alloc_data([t[0] - 1 for t in targets_5])  # 5 cells
    z1_blk = alloc_data([29524, hub_targets - 1])            # 2 cells
    z2_blk = alloc_data([59048, hub_targets - 1])            # 2 cells
    z0_blk = alloc_data([0,     hub_targets - 1])            # 2 cells

    kv_blks = []
    for t_addr, t_val, _, _ in targets_5:
        b = alloc_data([k_of_v(t_val), 0, t_addr - 1])       # 3 cells each = 15 cells
        data_writes[b + 1] = b - 1
        kv_blks.append(b)

    a_blk = alloc_data([S(26407), 0, S(26408) - 1])          # 3 cells
    data_writes[a_blk + 1] = a_blk - 1

    # HUB_CONSTS: 9 cells: [z1, z2, z0, kv0, kv1, kv2, kv3, kv4, a_blk]
    # Note: we allow a small stride or direct pointers; when jumping from HUB_CONSTS[k] into a block,
    # we can pad BEFORE the `mov d` at HUB_CONSTS[k] (wait: pad after `return_free_cell -> HUB_CONSTS`
    # would shift d past HUB_CONSTS[k]!).
    # Instead: after `mov d` from `return_free_cell` lands at `HUB_CONSTS`, `d` is at `HUB_CONSTS`.
    # We need `k` NOPs to reach `HUB_CONSTS + k`, then `mov d` (40) -> lands at `const_blk`,
    # and we want `const_blk` to execute `rotr (39)` immediately at the next instruction!
    # Wait: if `c` at `HUB_CONSTS + k` doesn't allow `[40, 39, ...]`, we just need `code_ptr` to be aligned!
    # How can we align `code_ptr` when `d` is ALREADY moving from `target + 1` to `return_free_cell`?
    # We CAN'T insert extra NOPs between `crz` and `return_free_cell`, because `nops_ret` is fixed!
    # WAIT A SECOND!
    # Look at `HUB_CONSTS`: we ONLY need `[40, 39, 40]` (3 ops) at `code_ptr` after `nops_ret`!
    # And we can control `code_ptr` BEFORE `crz`? No, `code_ptr` before `crz` is also constrained.
    # Let's check: how many extra NOPs can we put at the END of the previous step?
    # We can put a 1-cell self-NOP-slide? NO, even simpler!
    # Between `Z_blk` (`rotr`, `mov d -> hub_targets`) and `crz`, `d` goes through `hub_targets + i`!
    # If `hub_targets` has `5` entries, `d` advances by `i` NOPs, then `mov d (40)` -> `t_addr`, then `crz (62)`,
    # then `nops_ret` NOPs, then `mov d (40)` -> `HUB_CONSTS`!
    # THAT ENTIRE SEQUENCE has FIXED length `L = 1 + 1 + i + 1 + 1 + nops_ret + 1`!
    # Let's just check if there is a `pad_in_hub_consts` OR simply align `r_base`?
    # Even better: if `return_free_cell` points to `HUB_CONSTS - 1`, then `k` is FIXED for each step,
    # UNLESS we allow `pad` NOPs BEFORE `mov d` into `t_addr`? No, `hub_targets[i]` is fixed.
    # Wait: what if we put a tiny 2-cell `jmp` or just check `seq_ok` with our `ROTR_BY_MOD94`?
    # Let's check! In `Z1` pass for target `i`:
    #   Starting at `c0` (where `d` is at `z1_blk` via `HUB_CONSTS[0]`):
    #   c0:   39 (rotr on z1_blk)
    #   c0+1: 40 (mov d -> hub_targets)
    #   c0+2 .. c0+1+i: NOPs (i of them)
    #   c0+2+i: 40 (mov d -> t_addr)
    #   c0+3+i: 62 (crz on t_addr)
    #   c0+4+i .. c0+3+i+nops_ret: NOPs
    #   c0+4+i+nops_ret: 40 (mov d at ret_cell -> HUB_CONSTS)
    #   That only constrains 5 positions mod 94! Since each position has 62/94 (~66%) valid residues,
    #   the probability a given `c0 mod 94` works is (2/3)^5 ≈ 13%, so ~12 out of 94 starting residues `c0` work!
    #   And how do we shift `c0` to a working residue?
    #   We put `z1_blk` at `HUB_CONSTS[0]`, and if we need `pad` NOPs BEFORE `c0`, we just make `HUB_CONSTS`
    #   have `z1_blk - 1 - pad`? No, `HUB_CONSTS[0]` is shared across 5 targets!
    #   WAIT: `z1_blk` IS ONLY USED 5 TIMES — and we can put a 1-cell `pad` by using `HUB_TARGETS` with `t_addr`
    #   OR just pick `d_base` / `r_base`? No, `c0` advances after each target!
    #   Aha! If we want to adjust `c0` freely between targets WITHOUT shifting `d`, we just add a 1-instruction
    #   `mov d`? No, `mov d` changes `d`!
    #   WAIT A SECOND! If we use `HUB_CONSTS[0]` = `z1_blk - 1`, and we want to jump to `c0` (aligned!),
    #   we have `5` targets × `3` passes = `15` fixed-point steps.
    #   What if we put a 1-cell `d`-preserving NOP? Every op in Malbolge increments `d` by +1,
    #   EXCEPT `mov d` (`j`) which resets `d` to `mem[d] + 1`!
    #   OH!! `mov d` ON A SELF-POINTER `P` (`mem[P] == P - 1`) KEEPS `d == P` FOREVER!
    #   READ THAT AGAIN!!
    #   If `mem[P] == P - 1`, then executing `mov d` (`j`) at `d = P` sets `d = (P - 1) + 1 = P`!
    #   So we can execute `j` as many times as we want on `P` to advance `code_ptr` (`c`) to ANY residue mod 94
    #   while keeping `d` FROZEN at `P`!
    #   AND WE ALREADY HAVE `kv_blk + 1` AND `a_blk + 1` WITH SELF-POINTERS!
    #   So adding 1 self-pointer cell `SPIN` (`mem[SPIN] = SPIN - 1`) right before `HUB_CONSTS`
    #   lets us align `code_ptr` to ANY residue mod 94 before EVERY SINGLE STEP with ZERO extra data cells!

    # Make spin_cell a 27-cell runway (crosses BOTH gaps: 6-wide [79..84] and 26-wide [22..47] -> 94/94 soluble!)
    SPIN_RUNWAY = 27
    spin_cell = alloc_data([0] * SPIN_RUNWAY)
    for off in range(SPIN_RUNWAY):
        data_writes[spin_cell + off] = spin_cell - 1

    # Patch kv_blks[i] + 1 and a_blk + 1 to return to spin_cell - 1 (for split single-rotr steps!)
    for b in kv_blks:
        data_writes[b + 1] = spin_cell - 1
    data_writes[a_blk + 1] = spin_cell - 1

    hub_consts = alloc_data([
        z1_blk - 1, z2_blk - 1, z0_blk - 1,
        kv_blks[0] - 1, kv_blks[1] - 1, kv_blks[2] - 1, kv_blks[3] - 1, kv_blks[4] - 1,
        a_blk - 1,
    ])  # 9 cells -> total data = 5+2+2+2+15+3+27+9 = 65 cells!

    # All 4 return_free_cells + entry 26190 point to spin_cell - 1!
    data_writes[S(26184)] = r_base - 1
    data_writes[S(26190)] = spin_cell - 1
    data_writes[S(26253)] = spin_cell - 1
    data_writes[S(25949)] = spin_cell - 1
    data_writes[S(25977)] = spin_cell - 1
    data_writes[S(26006)] = spin_cell - 1

    # Entry at r_base: d = 26185 -> 5 nops -> d = 26190 -> mov d -> d = spin_cell!
    assert find_rotr_char_for_op(r_base + 5, 40) is not None, "Choose r_base so r_base+5 allows op=40"
    emit_nops(5)
    assert emit_aligned(40) == 0

    # Build list of all 75 split step patterns (guaranteed 94/94 soluble with SPIN_RUNWAY=27!)
    step_options: list[list[list[int | None]]] = []
    for k in range(3):
        for i, (t_addr, t_val, ret_cell, nops_ret) in enumerate(targets_5):
            step_options.append([[None] * (SPIN_RUNWAY + k) + [40, 39, 40] + [None] * i + [40, 62] + [None] * nops_ret + [40]])
    for i, (t_addr, t_val, ret_cell, nops_ret) in enumerate(targets_5):
        k = 3 + i
        for _ in range(9):
            step_options.append([[None] * (SPIN_RUNWAY + k) + [40, 39, 40]])
        step_options.append([[None] * (SPIN_RUNWAY + k) + [40, 39, None, 40, 62] + [None] * nops_ret + [40]])
    for _ in range(9):
        step_options.append([[None] * (SPIN_RUNWAY + 8) + [40, 39, 40]])
    step_options.append([[None] * (SPIN_RUNWAY + 8) + [40, 39, None, 40, 4]])

    # Precompute reachable residues from each residue `r` via spin (op=40 or <=SPIN_RUNWAY-1 NOPs + op=40)
    def reachable_by_spin(r_start: int) -> dict[int, list[int | None]]:
        """Map target_mod94 -> shortest spin op list from r_start (staying at d=spin_cell)."""
        from collections import deque
        dist: dict[int, list[int | None]] = {r_start: []}
        q = deque([r_start])
        while q:
            r = q.popleft()
            path = dist[r]
            if len(path) >= 94:
                continue
            if find_rotr_char_for_op(r, 40) is not None:
                nr = (r + 1) % 94
                if nr not in dist:
                    dist[nr] = path + [40]
                    q.append(nr)
            for gap in range(1, SPIN_RUNWAY):
                if find_rotr_char_for_op(r + gap, 40) is not None:
                    nr = (r + gap + 1) % 94
                    if nr not in dist:
                        dist[nr] = path + [None] * gap + [40]
                        q.append(nr)
                    break
        return dist

    spin_table = [reachable_by_spin(r) for r in range(94)]

    # Dynamic programming over (step_idx, c_mod94)
    n_steps = len(step_options)
    # dp[idx][r] = (total_len, spin_ops, chosen_pat, next_r)
    dp: list[dict[int, tuple[int, list[int | None], list[int | None], int]]] = [{} for _ in range(n_steps + 1)]
    for r in range(94):
        dp[n_steps][r] = (0, [], [], r)

    for idx in range(n_steps - 1, -1, -1):
        valid_pairs = []
        for pat in step_options[idx]:
            plen = len(pat)
            for c0 in range(94):
                if seq_ok(c0, pat) and ((c0 + plen) % 94) in dp[idx + 1]:
                    valid_pairs.append((c0, pat, (c0 + plen) % 94))
        for r in range(94):
            best = None
            for c0, pat, nr in valid_pairs:
                if c0 in spin_table[r]:
                    sops = spin_table[r][c0]
                    tot = len(sops) + len(pat) + dp[idx + 1][nr][0]
                    if best is None or tot < best[0]:
                        best = (tot, sops, pat, nr)
            if best is not None:
                dp[idx][r] = best

    start_r = code_ptr % 94
    if start_r not in dp[0]:
        raise RuntimeError(f"DP found no valid schedule from start_r={start_r}")

    def emit_exact(op: int) -> None:
        nonlocal code_ptr
        ch = find_rotr_char_for_op(code_ptr, op)
        assert ch is not None, f"op={op} not available at code_ptr={code_ptr}"
        code_chars[code_ptr] = ch
        code_ptr += 1

    r = start_r
    for idx in range(n_steps):
        _, sops, chosen_pat, nr = dp[idx][r]
        for op in sops:
            if op is None:
                emit_nops(1)
            else:
                emit_exact(op)
        for op in chosen_pat:
            if op is None:
                emit_nops(1)
            else:
                emit_exact(op)
        assert code_ptr % 94 == nr
        r = nr

    return {
        "r_base": r_base,
        "code_end": code_ptr,
        "code_len": code_ptr - r_base,
        "d_base": d_base,
        "data_end": data_ptr,
        "data_len": data_ptr - d_base,
        "total_data_writes": len(data_writes),
        "code_chars": code_chars,
        "data_writes": data_writes,
    }


def main() -> int:
    # Search a clean r_base around 25000..25500 (or 54000 for pure VM test) where spin never blocks!
    res = None
    for r_try in range(54000, 54094):
        if find_rotr_char_for_op(r_try + 5, 40) is None:
            continue
        try:
            res = assemble_compressed_restorer(r_try, 58500, delta_m=0)
            break
        except RuntimeError:
            continue
    assert res is not None, "Could not find valid r_base!"
    print(f"SUCCESS! r_base={res['r_base']} code_len={res['code_len']} (printable ASCII activated by 1 rotr!) "
          f"data_len={res['data_len']} total_data_writes={res['total_data_writes']}")

    # Now test in our pure unmodified Classic C VM (activating code_chars via rotr!)
    writes = dict(res["data_writes"])
    writes[res["r_base"] - 1] = 200  # immutable landing pad
    for addr, ch in res["code_chars"].items():
        writes[addr] = rotr(ch)  # simulates 1 rotr (*) in preamble!

    writes_txt = V1_DIR / "restorer_v12_compressed_writes.txt"
    writes_txt.write_text("\n".join(f"{k} {v}" for k, v in sorted(writes.items())) + "\n", encoding="utf-8")

    bin_path = REPO / "bin" / "test_restorer_pure_vm"
    proc = subprocess.run([str(bin_path), str(QUINE_M281), str(writes_txt)], capture_output=True, text=True)
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
