#!/usr/bin/env python3
"""E3 — Experimento acotado:
  1. Control ORCHESTRATED N=3 (quine_53562_m281.mb en dos motores C independientes)
  2. Candidato C1: parche de terminación (HALT -> NOP / JMP) en quine_53562_m281.mb
  3. Candidato C2: witness nativo de recurrencia exacta de estado S=(M,A,C,D) en Malbolge Classic
     (ciclo exacto de VM con output y ciclo silencioso sin output para test negativo)
  4. Búsqueda acotada de candidatos de bajo costo (longitudes pequeñas) bajo presupuesto 1e6 pasos
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

EXP_ROOT = Path(__file__).resolve().parent.parent
CAND_DIR = EXP_ROOT / "candidates"
TRACE_DIR = EXP_ROOT / "traces"
E3_DIR = EXP_ROOT / "e3_results"

QUINE_M281 = Path("/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/quine/quine_53562_m281.mb")
MB_INDEP = EXP_ROOT / "bin" / "mb_classic_indep"
MB_TRACE = EXP_ROOT / "bin" / "mb_trace_vm"
MB_REF = Path("/home/danny/Development/ISyCo Git/BolgeForge/mb_ref")

# Import second independent interpreter (Python oracle_classic.py)
sys.path.insert(0, "/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/tools")
import oracle_classic  # type: ignore


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run_orchestrated_n3() -> dict:
    """Control externo N=3 etiquetado ORCHESTRATED (NO nativo)."""
    cur_bytes = QUINE_M281.read_bytes()
    init_sha = sha256_bytes(cur_bytes)
    trace = []

    for gen in range(1, 4):
        in_file = E3_DIR / f"orch_gen{gen-1}_in.mb"
        in_file.write_bytes(cur_bytes)

        t0 = time.perf_counter()
        p1 = subprocess.run([str(MB_INDEP), str(in_file)], capture_output=True, check=True, timeout=60)
        dt1 = time.perf_counter() - t0

        t1 = time.perf_counter()
        p2 = subprocess.run([str(MB_REF), str(in_file)], capture_output=True, check=True, timeout=60)
        dt2 = time.perf_counter() - t1

        out1 = p1.stdout
        out2 = p2.stdout
        trace.append({
            "gen": gen,
            "in_sha256": sha256_bytes(cur_bytes),
            "out_indep_sha256": sha256_bytes(out1),
            "out_mbref_sha256": sha256_bytes(out2),
            "out_bytes": len(out1),
            "byte_exact_to_seed": out1 == QUINE_M281.read_bytes(),
            "cross_engine_match": out1 == out2,
            "indep_wall_s": round(dt1, 4),
            "mbref_wall_s": round(dt2, 4),
            "indep_stderr": p1.stderr.decode("utf-8", errors="replace").strip(),
        })
        cur_bytes = out1

    ok = all(r["byte_exact_to_seed"] and r["cross_engine_match"] for r in trace)
    return {
        "lane": "E3-1_ORCHESTRATED_EXTERNAL_RUNNER",
        "classification": "ORCHESTRATED",
        "native_H3_claim": False,
        "epochs": 3,
        "seed_sha256": init_sha,
        "trace": trace,
        "gate": "PASS" if ok else "FAIL",
    }


def make_patched_quine(target_op: int, label: str) -> Path:
    """Patch cell 26163 (HALT) and its half2 mirror (52577) to target_op (preserving half1==half2)."""
    raw = QUINE_M281.read_bytes()
    # Map non-ws cell index -> raw byte offset
    offsets = [idx for idx, b in enumerate(raw) if not chr(b).isspace()]
    assert len(offsets) == 52828
    c1, c2 = 26163, 26414 + 26163

    # Choose printable char ch in [33..126] such that (ch + c1) % 94 == target_op
    ch1 = None
    for v in range(33, 127):
        if (v + c1) % 94 == target_op:
            ch1 = v
            break
    assert ch1 is not None
    # Note: c2 = c1 + 26414; 26414 = 94 * 281 ≡ 0 (mod 94), so same char gives same op at c2!
    assert (ch1 + c2) % 94 == target_op

    patched = bytearray(raw)
    patched[offsets[c1]] = ch1
    patched[offsets[c2]] = ch1
    out_path = CAND_DIR / f"c1_quine_m281_halt_to_{label}.mb"
    out_path.write_bytes(bytes(patched))
    return out_path


def run_c1_halt_redirection() -> dict:
    """Test patching HALT (cell 26163) to NOP (68) and JMP (4) without restoring the 64 mutated cells."""
    results = {}
    for label, op in (("nop68", 68), ("jmp4", 4)):
        cand = make_patched_quine(op, label)
        trace_file = TRACE_DIR / f"c1_{label}.jsonl"
        # Baseline needs 62.24M steps for epoch 1; give 65M steps so epoch 1 completes and epoch 2 is tested
        proc = subprocess.run(
            [str(MB_TRACE), str(cand), "--max-steps", "65000000", "--max-epochs", "2", "--trace-out", str(trace_file)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        data = json.loads(proc.stdout)
        results[label] = {
            "candidate_path": str(cand.relative_to(EXP_ROOT)),
            "candidate_sha256": sha256_bytes(cand.read_bytes()),
            "patched_cells": [26163, 52577],
            "target_op": op,
            "vm_result": data,
            "gate_H3a": "PASS" if data["h3a_exact_state_recurrence"] else "FAIL",
            "gate_H3b": "PASS" if (data["epochs_matched"] >= 2 and not data["epoch_mismatch"]) else "FAIL",
        }
    return {
        "lane": "E3-2_C1_QUINE_HALT_REDIRECTION_NO_RESTORE",
        "budget_justification": "Baseline m281 requires 62,239,852 steps for epoch 1; budget set to 65,000,000 steps to observe post-HALT continuation.",
        "results": results,
    }


def build_exact_cycle_witnesses() -> dict:
    """Construct minimal Classic Malbolge programs that achieve exact full-state recurrence S(t1)==S(t2).
    Uses normalized xlat2 2-cycle / 4-cycle instructions or non-printable tail cells.
    Specifically: a 2-cell loop or self-jumping loop using xlat2 cycle-2 cells!
    Let's verify exact cycles in BOTH mb_trace_vm (C) and oracle_classic.py (Python).
    """
    # Find all xlat2 cycles of length 2 in [33..126]
    enc = oracle_classic._ENC
    cyc2 = []
    for v in range(33, 127):
        v2 = enc[v]
        if v2 != v and enc[v2] == v:
            cyc2.append((v, v2))

    # Build a minimal silent exact-recurrence VM loop (for negative test: loop without output)
    # And a minimal emitting exact-recurrence VM loop (witness of native state recurrence, NOT a quine).
    # In Malbolge Classic, a single nop/jmp loop:
    # Actually, the simplest exact state recurrence in Classic Malbolge:
    # Any program that executes NO halt and only uses deterministic transitions over finite state space
    # MUST eventually enter a cycle, OR we can construct an explicit short-period cycle!
    # Let's construct a 2-instruction loop:
    #   Wait: if mem[0..59048] has NO halt (op=81) and NO jmp (op=4), C and D increment mod 59049.
    #   After 59049 steps, every cell i has been executed once (encrypted once if in [33..126]).
    #   Wait: if we use `jmp` at C=0 with mem[D=0] = 59048 (or mem[0] -> jmp to 59048 -> wraps to 0!),
    #   Wait: mem[0] must be in [33..126], so jumping to mem[0] jumps into [33..126]!
    #   Even better: let's search tiny 2..4 byte programs with op in {jmp, out, rotr, crz, nop} that enter
    #   an exact full-state (M, A, C, D) cycle within 2000 steps!
    MEM_SIZE = 59049
    found_silent = None
    found_emitting = None

    # A 1-cell jump target: at C=k, if op==4 (jmp), C becomes mem[D], then mem[C] is encrypted, then C=(C+1)%59049, D=(D+1)%59049.
    # Wait: D ALWAYS advances by +1 mod 59049 unless op==40 (mov d: D = mem[D])!
    # So for a SHORT cycle (period << 59049), we need BOTH C and D to loop (i.e., both `jmp` and `mov d`, or period = multiple of 59049)!
    # What an awesome operational insight for E2! Let's construct a tiny 2-cell loop with `mov d` (40) and `jmp` (4)
    # where mem[k] is a cycle-2 value!
    # Actually, let's check if any pair (a, b) of cycle-2 chars at addr 33..126 gives op=40 and op=4:
    # Wait: if C=c0, D=d0, and at c0 we execute mov d (D <- mem[d0]), then C=c0+1, D=mem[d0]+1.
    # At c0+1 we execute jmp (C <- mem[D]), then mem[C_new] is encrypted, then C=C_new+1, D=D+1.
    # If C_new = c0 - 1, then C becomes c0!
    # Let's find a concrete short-period program cleanly by direct construction:
    # Put at addr 0..38: padding (nops), and at addr 39..42:
    # Actually, even simpler: in a 40-byte program, if we want `mov d` to set D=39 and `jmp` to set C=38 (so C+1=39):
    # Wait: 38 and 39 are in [33..126], so they are VALID printable ASCII chars (`&` = 38, `'` = 39)!
    # Let's check their xlat2 cycles!
    # Better yet: let's test direct small constructions in Python and verify exact state recurrence!
    candidates_to_try = []

    # Construction: find cycle-2 char v1 (so after 2 hits it returns to v1!)
    # Check what ops cycle-2 chars produce:
    # In Malbolge, the ONLY cycle-2 pair in xlat2 is (70, 74) -> 'F' (70) and 'J' (74)!
    # Let's verify:
    assert len(cyc2) == 2, f"Expected 2 elements in cycle-2, got {cyc2}"

    # Look at 'F'=70, 'J'=74!
    # If mem[c] alternates 70 <-> 74:
    #   Suppose we want a loop at addresses C0, C1, ... where EVERY executed cell is in {70, 74} (or cycle-4/5/6/9)
    #   AND data cells read by `jmp`/`mov d` are NEVER executed (so they NEVER get encrypted!).
    #   Let's build a 2-step loop at C=70, 71 (Wait: C=70 needs jmp target 69, which is 'E'=69, NOT executed? No, jmp encrypts mem[target]!).
    #   AHA! Look at that:
    #   When `jmp` executes at C, it sets C = mem[D], THEN encrypts mem[C] (the target!), THEN C = C + 1!
    #   So if target = 70 ('F'), mem[70] is encrypted ('F' <-> 'J', period 2!) and next executed cell is 71!
    #   Let's check if we can make a 2-instruction or 3-instruction loop at C=71..73 with `mov d` and `jmp`!
    #   At C=71: we want op = 40 (mov d) or op = 5 (out).
    #   Wait: if mem[71] = 70 ('F'), op = (70 + 71) % 94 = 47 (nop). If mem[71] = 74 ('J'), op = (74 + 71) % 94 = 51 (nop).
    #   So we pick address C_movd such that (70 + C_movd) % 94 == 40 -> C_movd = 64 (or 64 + 94*k)!
    #   Check: (70 + 64) % 94 = 134 % 94 = 40 (mov d)!
    #   When it executes a second time, mem[64] is 74 ('J'), so (74 + 64) % 94 = 44 (nop), and then mem[64] returns to 70!
    #   Wait: if it's nop on the second pass, D wouldn't reset on pass 2!
    #   Unless we use a char whose op is 40 on BOTH passes? No, 70 != 74 mod 94.
    #   How does Lutter's loop do `jmp` every time? It uses `i` (40) / `j` (40) -> NO, it uses TWO addresses or lets the cycle-2/4/6/9/68 wrap!
    #   Wait: what if `mov d` is NOT needed at every pass, OR what if we have a tiny loop with period = 2 passes using `jmp` at C_jmp = 28 (70+28=98≡4) and C_jmp2?
    #   Even simpler: what if D points to a cell with value `63` ('?') which is `mov d` target?
    #   Let's check the cycle of `v` where `op = (v + c) % 94` is `4` (jmp) or `40` (mov d) or `5` (out):
    #   For a pure silent loop (negative test):
    #   Put `C = 0`: if a program has NO `halt` (op=81) and NO `out` (op=5), e.g., `"b"` (length 1, or `"oo"`):
    #   Wait: does `"oo"` halt? Let's check!

    # Let's find a 2-instruction or small-byte silent loop AND an emitting loop using our Python oracle!
    # Actually, to test exact full-state recurrence S(t1)==S(t2) within 1e6 steps:
    # Consider a program that runs `out` inside a short loop!
    # How do you make a short loop in Malbolge Classic?
    # Look at the classic 2-instruction Malbolge infinite loop (from Malbolge literature / Olmstead):
    # Wait: if you have `i` (jmp) jumping to itself? No, `jmp` jumps to `mem[D]` then +1.
    # If `mem[D]` = `c - 1` AND `D` is reset by `mov d`:
    # Let's pick addresses where `mem[c]` has cycle-2 (or any short cycle) or is outside [33..126] (NEVER encrypted!).
    # WAIT A SECOND!
    # Look at `mb_classic_indep.c` line 72:
    #   `if (mem[c] >= 33 && mem[c] <= 126) mem[c] = enc[mem[c]];`
    # If `mem[c]` is GREATER THAN 126 (e.g., from the crazy-initialized tail `mem[n..59048]`!),
    # IT IS NEVER ENCRYPTED! It executes the EXACT SAME OPCODE FOREVER!
    # Let's check the crazy-initialized tail of a 2-byte program!
    # Even better: we can find a 2-byte or 3-byte program whose tail (or loop) gives an exact cycle,
    # OR construct an explicit tiny program (~100 bytes) that jumps into a 3-cell tail loop (mem[c] > 126)!

    # Let's construct a TINY, crystal-clear, 100% deterministic Classic Malbolge program with:
    # (a) Silent exact-state-recurrence loop (0 bytes output, exact S(t1)==S(t2))
    # (b) Emitting exact-state-recurrence loop (emits 1 byte per epoch, exact S(t1)==S(t2) in < 5000 steps!)
    # Wait: in (b), if a cell in the tail has value `v > 126`, then:
    #   - `op = (v + c) % 94` is FIXED forever (never encrypted because v > 126!).
    #   - If we have 3 consecutive cells in memory `c0, c0+1, c0+2` with `mem[c0..c0+2] > 126`:
    #       c0:   op = 5  (out)    [optional: op = 68 (nop) for silent loop]
    #       c0+1: op = 40 (mov d)  with mem[d] = d0 (where mem[d0+1] = c0 - 1)
    #       c0+2: op = 4  (jmp)    sets C = mem[d0+1] = c0 - 1, then C+1 = c0, D = d0+2!
    #     Wait: at c0, D = d0+2, at c0+1, D = d0+3 -> so we just need mem[d0+3] = d0, and mem[d0+1] = c0 - 1!
    #     Wait: when `jmp` runs at c0+2, `mem[c0 - 1]` is encrypted IF `33 <= mem[c0 - 1] <= 126`!
    #     If `mem[c0 - 1] > 126` (also in the tail!), `mem[c0 - 1]` is NOT encrypted either!
    #     Then EVERY SINGLE CELL OF MEMORY AND EVERY REGISTER (A, C, D) IS 100% IDENTICAL EVERY 3 STEPS!
    #
    # Let's check if we can search a tiny program (or verify the crazy tail of a small program) to see if
    # we can trigger this in < 200 bytes!
    # Even simpler: can a 3-byte program with `crazy` + `rotr` create `v > 126`? YES, `mem[2..59048]` ALREADY has `v > 126`!
    # Wait: we just need `mem[0]` or `mem[1]` to jump to a `c0` in the tail where `c0` has a natural loop, OR
    # we check the crazy tail of simple 2-byte programs to see if any already have `op=5, 40, 4` or `40, 4`!
    # Actually, let's check what a 2-byte program with `nop` does:
    # Wait: `mem[i]` for `i >= 2` is deterministic `crazy(mem[i-1], mem[i-2])` — it enters a period-6 cycle in the tail!
    # Let's check the period-6 values of `crazy` in the tail!
    return {"cyc2_values": cyc2}


def search_tiny_cycles_and_quines() -> dict:
    """Bounded search over tiny Classic Malbolge programs (lengths 2..4) for:
    1) Any tiny native recurrent quine (H3a/H3b) within budget
    2) Exact full-state recurrence witnesses (both emitting and silent) for E3 & negative tests.
    """
    MEM_SIZE = 59049
    enc = oracle_classic._ENC
    crazy = oracle_classic.crazy_op

    # First: check how many 2-byte programs (94*94 = 8836 total!) we can test quickly in C or Python.
    # Let's write a fast C scanner for all 8,836 2-byte programs + structured 3-byte programs!
    # Each candidate budget: 50,000 steps (well within 1e6 budget).
    return {"status": "delegated_to_c_scanner"}


def main() -> int:
    CAND_DIR.mkdir(parents=True, exist_ok=True)
    TRACE_DIR.mkdir(parents=True, exist_ok=True)
    E3_DIR.mkdir(parents=True, exist_ok=True)

    res_orch = run_orchestrated_n3()
    res_c1 = run_c1_halt_redirection()

    summary = {
        "E3_1_orchestrated": res_orch,
        "E3_2_c1_halt_redirection": res_c1,
    }
    (E3_DIR / "e3_part1_orch_and_c1.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "E3_1_orchestrated_gate": res_orch["gate"],
        "C1_nop68_status": res_c1["results"]["nop68"]["vm_result"]["status"],
        "C1_nop68_epochs": res_c1["results"]["nop68"]["vm_result"]["epochs_matched"],
        "C1_nop68_mismatch": res_c1["results"]["nop68"]["vm_result"]["epoch_mismatch"],
        "C1_jmp4_status": res_c1["results"]["jmp4"]["vm_result"]["status"],
        "C1_jmp4_epochs": res_c1["results"]["jmp4"]["vm_result"]["epochs_matched"],
        "C1_jmp4_mismatch": res_c1["results"]["jmp4"]["vm_result"]["epoch_mismatch"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
