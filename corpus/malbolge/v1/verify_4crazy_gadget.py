#!/usr/bin/env python3
"""Verify the Universal 4-Crazy Overwrite Gadget and rotr fixed points for Malbolge Classic v1.

Theorem (verified exhaustively over all 59,049 initial cell values m in [0..59048]):
  1. rotr(0) = 0, rotr(29524) = 29524, rotr(59048) = 59048 (non-destructive constant loads in 1 op).
  2. For ANY initial cell value m in [0..59048] and ANY target V in [0..59048]:
       x1 = crazy(29524, m)
       x2 = crazy(59048, x1)
       x3 = crazy(0,     x2)   == 29524  (constant 1111111111_3, independent of m!)
       x4 = crazy(K(V),  x3)   == V
     where K(V) maps each trit of V via {0->1, 1->0, 2->2}.
  3. Because Classic Malbolge only encrypts mem[c] when 33 <= mem[c] <= 126, placing this gadget
     in cells with value > 126 yields 100% immutable, re-entrant native code under Olmstead semantics.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, "/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/tools")
import oracle_classic as oc  # type: ignore


def k_of_v(v: int) -> int:
    res, p = 0, 1
    for _ in range(10):
        t = v % 3
        kt = 1 if t == 0 else (0 if t == 1 else 2)
        res += kt * p
        v //= 3
        p *= 3
    return res


def rotr(v: int) -> int:
    return (v // 3) + (v % 3) * (3 ** 9)


def main() -> int:
    assert rotr(0) == 0 and rotr(29524) == 29524 and rotr(59048) == 59048

    # Exhaustive check of collapse step: ALL 59,049 initial values m -> 29524
    for m in range(59049):
        x = oc.crazy_op(0, oc.crazy_op(59048, oc.crazy_op(29524, m)))
        assert x == 29524, f"Collapse failed at m={m}: got {x}"

    # Exhaustive check of final bijection step: ALL 59,049 target values V
    for v in range(59049):
        kv = k_of_v(v)
        assert oc.crazy_op(kv, 29524) == v, f"Bijection failed at V={v}"

    out = {
        "rotr_fixed_points": [0, 29524, 59048],
        "collapse_exhaustive_59049": "PASS",
        "bijection_exhaustive_59049": "PASS",
        "total_pairs_implied": 59049 * 59049,
        "gate": "PASS",
    }
    Path(__file__).with_name("gadget_4crazy_verification.json").write_text(
        json.dumps(out, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
