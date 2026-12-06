#!/usr/bin/env python3
"""E0 — Inventario y verificación baseline para Malbolge Ouroboros v0."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

EXP_ROOT = Path(__file__).resolve().parent.parent
BASELINE_DIR = EXP_ROOT / "baseline"
BIN_DIR = EXP_ROOT / "bin"

SOURCES = {
    "compose_src": Path("/home/danny/Development/ISyCo/docs/agent/memory/malbolge-ouroboros-v0-20261206.md"),
    "quine_m281": Path("/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/quine/quine_53562_m281.mb"),
    "lutter_2015": Path("/home/danny/Development/ISyCo Git/BolgeForge/reference/malbolge_org/quine.mal"),
    "lutter_2012": Path("/home/danny/Development/ISyCo Git/BolgeForge/reference/malbolge_org/quine-2012.mal"),
    "mb_classic_indep_c": Path("/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/quine/evidence/mb_classic_indep.c"),
    "mb_ref_bin": Path("/home/danny/Development/ISyCo Git/BolgeForge/mb_ref"),
    "oracle_classic_py": Path("/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/tools/oracle_classic.py"),
}

REPOS = {
    "ISyCo": Path("/home/danny/Development/ISyCo"),
    "MALBOLGE-MB-DATABASE": Path("/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE"),
    "BolgeForge": Path("/home/danny/Development/ISyCo Git/BolgeForge"),
    "Kaleidoscope": Path("/home/danny/Development/ISyCo Git/Kaleidoscope"),
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def git_info(repo: Path) -> dict:
    commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    status = subprocess.check_output(["git", "-C", str(repo), "status", "--short"], text=True)
    lines = [ln for ln in status.splitlines() if ln.strip()]
    return {
        "path": str(repo),
        "head_commit": commit,
        "dirty": len(lines) > 0,
        "dirty_entries_count": len(lines),
    }


def program_stats(path: Path) -> dict:
    raw = path.read_bytes()
    non_ws = bytes(b for b in raw if not chr(b).isspace())
    nl_count = raw.count(b"\n")
    return {
        "path": str(path),
        "bytes_total": len(raw),
        "bytes_program_non_ws": len(non_ws),
        "newlines": nl_count,
        "sha256": sha256_bytes(raw),
    }


def run_engine(cmd: list[str], src_path: Path, out_path: Path, err_path: Path, timeout_s: int = 60) -> dict:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, timeout=timeout_s)
    dt = time.perf_counter() - t0
    out_path.write_bytes(proc.stdout)
    err_path.write_bytes(proc.stderr)
    src_bytes = src_path.read_bytes()
    exact_match = proc.stdout == src_bytes
    return {
        "cmd": cmd,
        "returncode": proc.returncode,
        "wall_seconds": round(dt, 4),
        "out_bytes": len(proc.stdout),
        "out_sha256": sha256_bytes(proc.stdout),
        "src_sha256": sha256_bytes(src_bytes),
        "byte_exact_quine": exact_match,
        "stderr": proc.stderr.decode("utf-8", errors="replace").strip(),
        "out_file": str(out_path.relative_to(EXP_ROOT)),
        "err_file": str(err_path.relative_to(EXP_ROOT)),
    }


def main() -> int:
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)
    BIN_DIR.mkdir(parents=True, exist_ok=True)

    # Copy compose verbatim
    shutil.copy2(SOURCES["compose_src"], EXP_ROOT / "COMPOSE.md")

    # Compile independent C oracle
    mb_indep_bin = BIN_DIR / "mb_classic_indep"
    subprocess.run(
        ["gcc", "-O2", "-Wall", "-Wextra", "-o", str(mb_indep_bin), str(SOURCES["mb_classic_indep_c"])],
        check=True,
    )

    gcc_ver = subprocess.check_output(["gcc", "--version"], text=True).splitlines()[0].strip()
    py_ver = sys.version.split()[0]

    # Verify baseline quines on 2 independent C interpreters
    verifications = {}
    for key in ("quine_m281", "lutter_2015", "lutter_2012"):
        p = SOURCES[key]
        stats = program_stats(p)
        r_indep = run_engine(
            [str(mb_indep_bin), str(p)],
            p,
            BASELINE_DIR / f"{key}.mb_classic_indep.out",
            BASELINE_DIR / f"{key}.mb_classic_indep.err",
        )
        r_mbref = run_engine(
            [str(SOURCES["mb_ref_bin"]), str(p)],
            p,
            BASELINE_DIR / f"{key}.mb_ref.out",
            BASELINE_DIR / f"{key}.mb_ref.err",
        )
        verifications[key] = {
            "stats": stats,
            "mb_classic_indep": r_indep,
            "mb_ref": r_mbref,
            "cross_engine_identical_output": r_indep["out_sha256"] == r_mbref["out_sha256"],
            "gate_H2": "PASS" if (r_indep["byte_exact_quine"] and r_mbref["byte_exact_quine"]) else "FAIL",
        }

    # Check delta m281 vs Lutter
    m281 = verifications["quine_m281"]["stats"]
    l15 = verifications["lutter_2015"]["stats"]
    l12 = verifications["lutter_2012"]["stats"]

    inventory = {
        "experiment": "MALBOLGE_OUROBOROS_V0",
        "compose_slug": "malbolge-ouroboros-v0-20261206",
        "compose_sha256_file": sha256_file(EXP_ROOT / "COMPOSE.md"),
        "environment": {
            "python": py_ver,
            "gcc": gcc_ver,
            "platform": sys.platform,
        },
        "repos": {name: git_info(path) for name, path in REPOS.items()},
        "interpreters": {
            "mb_classic_indep": {
                "source": str(SOURCES["mb_classic_indep_c"]),
                "source_sha256": sha256_file(SOURCES["mb_classic_indep_c"]),
                "compiled_bin": str(mb_indep_bin.relative_to(EXP_ROOT)),
                "flags": ["-O2", "-Wall", "-Wextra"],
                "dialect": "Classic 3^10 (59049 cells), Olmstead semantics",
            },
            "mb_ref_bolgeforge": {
                "binary": str(SOURCES["mb_ref_bin"]),
                "binary_sha256": sha256_file(SOURCES["mb_ref_bin"]),
                "dialect": "Classic 3^10 (59049 cells), BolgeForge reference C oracle",
            },
            "oracle_classic_py": {
                "source": str(SOURCES["oracle_classic_py"]),
                "source_sha256": sha256_file(SOURCES["oracle_classic_py"]),
                "dialect": "Classic 3^10 (59049 cells), Python reference oracle",
            },
        },
        "kaleidoscope_note": {
            "path": str(REPOS["Kaleidoscope"]),
            "architecture": "Closed-loop external ring: FLOW-B -> BEAT -> WAV -> detector -> intention -> FLOW-RG",
            "relevance": "Analogy for ORCHESTRATED external ring control; NOT native single-VM Malbolge recurrence",
        },
        "mb_database_python_track_note": {
            "path": "/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/python/README.md",
            "finding": "NOT a Malbolge->Python translator for exec(). python.mb (Python hosted on Malbolge) is NOT_DEMONSTRATED; classic_compiler.py is host-side Python-subset->Classic compiler.",
        },
        "baseline_verifications": verifications,
        "deltas_m281_vs_lutter": {
            "vs_lutter_2015_total_bytes": m281["bytes_total"] - l15["bytes_total"],
            "vs_lutter_2012_total_bytes": m281["bytes_total"] - l12["bytes_total"],
            "vs_lutter_program_bytes": m281["bytes_program_non_ws"] - l15["bytes_program_non_ws"],
        },
    }

    (EXP_ROOT / "inventory.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "H2_m281": verifications["quine_m281"]["gate_H2"],
        "H2_lutter_2015": verifications["lutter_2015"]["gate_H2"],
        "H2_lutter_2012": verifications["lutter_2012"]["gate_H2"],
        "deltas": inventory["deltas_m281_vs_lutter"],
        "m281_indep_stderr": verifications["quine_m281"]["mb_classic_indep"]["stderr"],
        "m281_indep_sec": verifications["quine_m281"]["mb_classic_indep"]["wall_seconds"],
        "m281_mbref_sec": verifications["quine_m281"]["mb_ref"]["wall_seconds"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
