#!/usr/bin/env python3
"""E1 — Runner de controles Python A (clásica), B (single-process exec) y C (runner externo)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

EXP_ROOT = Path(__file__).resolve().parent.parent
PY_DIR = EXP_ROOT / "python_controls"
EV_DIR = PY_DIR / "evidence"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run_a() -> dict:
    path_a = PY_DIR / "quine_a_classic.py"
    src = path_a.read_bytes()
    proc = subprocess.run([sys.executable, str(path_a)], capture_output=True, check=True, timeout=15)
    out = proc.stdout
    return {
        "control": "A_classic_quine",
        "path": str(path_a.relative_to(EXP_ROOT)),
        "src_bytes": len(src),
        "out_bytes": len(out),
        "src_sha256": sha256_bytes(src),
        "out_sha256": sha256_bytes(out),
        "byte_exact": src == out,
        "gate": "PASS" if src == out else "FAIL",
    }


def run_b() -> dict:
    path_b = PY_DIR / "quine_b_single_process.py"
    src = path_b.read_bytes()
    src_sha = sha256_bytes(src)
    proc = subprocess.run([sys.executable, str(path_b)], capture_output=True, check=True, timeout=15)
    payload = json.loads(proc.stdout.decode("utf-8"))
    trace = payload["trace"]
    pids = {e["pid"] for e in trace} | {payload["pid"]}
    depths = {e["stack_depth"] for e in trace}
    shas = {e["src_sha256"] for e in trace}
    all_exact = shas == {src_sha}
    single_pid = len(pids) == 1
    const_stack = len(depths) == 1
    ok = all_exact and single_pid and const_stack and payload["epochs"] == 5
    return {
        "control": "B_single_process_self_exec",
        "path": str(path_b.relative_to(EXP_ROOT)),
        "src_bytes": len(src),
        "src_sha256": src_sha,
        "epochs": payload["epochs"],
        "single_pid": single_pid,
        "pid": payload["pid"],
        "stack_depths_observed": sorted(depths),
        "constant_stack_depth": const_stack,
        "all_epochs_byte_exact_to_disk_source": all_exact,
        "state_partition": {
            "conserved": ["source_bytes_Q", "source_sha256", "process_pid", "stack_depth"],
            "varying_explicit_observer": ["S.gen (1..5)", "S.trace (append-only)", "S.next_src (handoff slot)"],
            "counter_location": "explicit in-process dict _OURO_STATE passed to exec namespace (trampoline avoids stack growth)",
        },
        "trace": trace,
        "gate_H1": "PASS" if ok else "FAIL",
    }


def run_c(epochs: int = 5) -> dict:
    path_a = PY_DIR / "quine_a_classic.py"
    cur = path_a.read_bytes()
    init_sha = sha256_bytes(cur)
    trace = []
    for gen in range(1, epochs + 1):
        proc = subprocess.run(
            [sys.executable, "-c", cur.decode("utf-8")],
            capture_output=True,
            check=True,
            timeout=15,
        )
        nxt = proc.stdout
        trace.append({
            "gen": gen,
            "in_sha256": sha256_bytes(cur),
            "out_sha256": sha256_bytes(nxt),
            "out_bytes": len(nxt),
            "byte_exact": nxt == cur,
        })
        cur = nxt
    ok = all(e["byte_exact"] for e in trace) and sha256_bytes(cur) == init_sha
    return {
        "control": "C_external_runner_orchestrated",
        "classification": "ORCHESTRATED",
        "seed_path": str(path_a.relative_to(EXP_ROOT)),
        "epochs": epochs,
        "seed_sha256": init_sha,
        "final_sha256": sha256_bytes(cur),
        "trace": trace,
        "gate": "PASS" if ok else "FAIL",
    }


def main() -> int:
    EV_DIR.mkdir(parents=True, exist_ok=True)
    res_a = run_a()
    res_b = run_b()
    res_c = run_c(epochs=5)
    summary = {"A": res_a, "B": res_b, "C": res_c}
    (EV_DIR / "e1_python_controls.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    with (EV_DIR / "e1_trace.jsonl").open("w", encoding="utf-8") as f:
        for row in res_b["trace"]:
            f.write(json.dumps({"control": "B", **row}) + "\n")
        for row in res_c["trace"]:
            f.write(json.dumps({"control": "C", **row}) + "\n")
    print(json.dumps({
        "A_gate": res_a["gate"],
        "B_gate_H1": res_b["gate_H1"],
        "B_stack_depths": res_b["stack_depths_observed"],
        "B_single_pid": res_b["single_pid"],
        "C_gate": res_c["gate"],
    }, indent=2))
    return 0 if (res_a["gate"] == "PASS" and res_b["gate_H1"] == "PASS" and res_c["gate"] == "PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
