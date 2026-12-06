#!/usr/bin/env python3
"""Verification & Negative Test Suite for MALBOLGE_OUROBOROS_V0 (E1, E2, E3).

Cross-checks C VM witnesses against the independent Python oracle (oracle_classic.py)
and runs all 5 required negative tests from COMPOSE.md.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

EXP_ROOT = Path(__file__).resolve().parent.parent
MB_TRACE = EXP_ROOT / "bin" / "mb_trace_vm"
QUINE_M281 = Path("/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/quine/quine_53562_m281.mb")

sys.path.insert(0, "/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/tools")
import oracle_classic  # type: ignore


def step_oracle_to_snapshots(source: str, t1: int, t2: int):
    """Run independent Python oracle_classic semantics and capture exact (mem, a, c, d, out) at t1 and t2."""
    mem = oracle_classic.load_memory(source)
    a, c, d = 0, 0, 0
    out = []
    snap1 = None
    snap2 = None
    for step in range(1, t2 + 1):
        cell = mem[c]
        op = (cell + c) % 94
        if op == 4:
            c = mem[d]
        elif op == 5:
            out.append(a & 0xFF)
        elif op == 23:
            a = 59048
        elif op == 39:
            v = mem[d]
            mem[d] = (v // 3) + (v % 3) * (3 ** 9)
            a = mem[d]
        elif op == 40:
            d = mem[d]
        elif op == 62:
            mem[d] = oracle_classic.crazy_op(a, mem[d])
            a = mem[d]
        elif op == 81:
            raise AssertionError(f"Unexpected HALT at step {step}")
        if 33 <= mem[c] <= 126:
            mem[c] = oracle_classic._ENC[mem[c]]
        c = (c + 1) % oracle_classic.MEM_SIZE
        d = (d + 1) % oracle_classic.MEM_SIZE
        if step == t1:
            snap1 = (list(mem), a, c, d, bytes(out))
        elif step == t2:
            snap2 = (list(mem), a, c, d, bytes(out))
    return snap1, snap2


def check_h3a_gate(mem1: list[int], regs1: tuple[int, int, int],
                   mem2: list[int], regs2: tuple[int, int, int],
                   epoch_out: bytes, expected_source: bytes,
                   is_orchestrated: bool = False) -> tuple[bool, str]:
    """Strict H3a gate: native only, full mem+regs equality, and exact source emission."""
    if is_orchestrated:
        return False, "REJECT_ORCHESTRATED_NOT_NATIVE"
    if len(epoch_out) == 0:
        return False, "REJECT_SILENT_LOOP_NO_OUTPUT"
    if epoch_out != expected_source:
        return False, "REJECT_OUTPUT_MISMATCH_NOT_QUINE"
    if regs1 != regs2:
        return False, "REJECT_REG_MISMATCH"
    if mem1 != mem2:
        return False, "REJECT_FULL_MEMORY_MISMATCH"
    return True, "PASS_H3A"


def test_cross_interpreter_c2_emitting_cycle() -> dict:
    """Verify 2-byte witness '4}' exact full-state cycle (t1=255, t2=415) on independent Python oracle."""
    src_path = EXP_ROOT / "candidates" / "c2_emitting_exact_cycle_4brace.mb"
    src = src_path.read_text(encoding="ascii")
    s1, s2 = step_oracle_to_snapshots(src, 255, 415)
    assert s1 is not None and s2 is not None
    mem1, a1, c1, d1, out1 = s1
    mem2, a2, c2, d2, out2 = s2
    period_out = out2[len(out1):]
    exact_state = (mem1 == mem2) and ((a1, c1, d1) == (a2, c2, d2))
    is_quine, reason = check_h3a_gate(mem1, (a1, c1, d1), mem2, (a2, c2, d2), period_out, src.encode("ascii"))
    assert exact_state, "Expected exact full-state recurrence for witness '4}'"
    assert len(period_out) == 2 and not is_quine and reason == "REJECT_OUTPUT_MISMATCH_NOT_QUINE"
    return {
        "test": "cross_interpreter_c2_emitting_cycle",
        "source": src,
        "t1": 255, "t2": 415, "period": 160,
        "exact_full_state_recurrence_python_oracle": exact_state,
        "regs_at_boundary": {"a": a1, "c": c1, "d": d1},
        "period_out_hex": period_out.hex(),
        "is_quine_H3a": is_quine,
        "gate_reason": reason,
        "result": "PASS",
    }


def test_negative_1_altered_output() -> dict:
    """Negative test 1: 1-byte altered output must FAIL quine/H3a gate."""
    src = b"4}"
    altered = b"4~"
    mem = [0] * oracle_classic.MEM_SIZE
    ok, reason = check_h3a_gate(mem, (0, 0, 0), mem, (0, 0, 0), altered, src)
    assert not ok and reason == "REJECT_OUTPUT_MISMATCH_NOT_QUINE"
    return {"test": "neg1_altered_output", "rejected": not ok, "reason": reason, "result": "PASS"}


def test_negative_2_external_restart() -> dict:
    """Negative test 2: ORCHESTRATED external runner must NEVER pass native H3a gate."""
    src = b"quine"
    mem = [0] * oracle_classic.MEM_SIZE
    ok, reason = check_h3a_gate(mem, (0, 0, 0), mem, (0, 0, 0), src, src, is_orchestrated=True)
    assert not ok and reason == "REJECT_ORCHESTRATED_NOT_NATIVE"
    return {"test": "neg2_external_restart_orchestrated", "rejected": not ok, "reason": reason, "result": "PASS"}


def test_negative_3_silent_loop_no_output() -> dict:
    """Negative test 3: Silent exact cycle '-o' (t1=31, t2=55, 0 bytes out) must FAIL H3a gate."""
    src_path = EXP_ROOT / "candidates" / "c3_silent_exact_cycle_dasho.mb"
    src = src_path.read_text(encoding="ascii")
    s1, s2 = step_oracle_to_snapshots(src, 31, 55)
    assert s1 is not None and s2 is not None
    mem1, a1, c1, d1, out1 = s1
    mem2, a2, c2, d2, out2 = s2
    assert mem1 == mem2 and (a1, c1, d1) == (a2, c2, d2)
    assert len(out1) == 0 and len(out2) == 0
    ok, reason = check_h3a_gate(mem1, (a1, c1, d1), mem2, (a2, c2, d2), b"", src.encode("ascii"))
    assert not ok and reason == "REJECT_SILENT_LOOP_NO_OUTPUT"
    return {
        "test": "neg3_silent_loop_no_output",
        "source": src,
        "exact_vm_cycle_verified_python": True,
        "out_bytes": 0,
        "rejected_for_H3a": not ok,
        "reason": reason,
        "result": "PASS",
    }


def test_negative_4_incomplete_state_false_positive() -> dict:
    """Negative test 4: Identical (A,C,D) + identical output, but 1 differing memory cell must FAIL H3a."""
    src = b"4}"
    mem1 = [0] * oracle_classic.MEM_SIZE
    mem2 = list(mem1)
    mem2[42000] = 1
    ok, reason = check_h3a_gate(mem1, (10, 20, 30), mem2, (10, 20, 30), src, src)
    assert not ok and reason == "REJECT_FULL_MEMORY_MISMATCH"
    return {"test": "neg4_incomplete_state_1cell_diff", "rejected": not ok, "reason": reason, "result": "PASS"}


def test_negative_5_budget_exhaustion() -> dict:
    """Negative test 5: Budget exhaustion (max_steps=100) must report MAX_STEPS and never PASS."""
    proc = subprocess.run(
        [str(MB_TRACE), str(QUINE_M281), "--max-steps", "100"],
        capture_output=True, text=True, check=True, timeout=15,
    )
    data = json.loads(proc.stdout)
    assert data["status"] == "MAX_STEPS"
    assert data["epochs_matched"] == 0
    assert data["h3a_exact_state_recurrence"] is False
    return {
        "test": "neg5_budget_exhaustion",
        "status": data["status"],
        "steps": data["steps"],
        "epochs_matched": data["epochs_matched"],
        "h3a": data["h3a_exact_state_recurrence"],
        "result": "PASS",
    }


def main() -> int:
    results = [
        test_cross_interpreter_c2_emitting_cycle(),
        test_negative_1_altered_output(),
        test_negative_2_external_restart(),
        test_negative_3_silent_loop_no_output(),
        test_negative_4_incomplete_state_false_positive(),
        test_negative_5_budget_exhaustion(),
    ]
    out_file = EXP_ROOT / "e3_results" / "tests_and_negative_gates.json"
    out_file.write_text(json.dumps({"all_passed": True, "tests": results}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total_tests": len(results), "all_passed": True}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
