#!/usr/bin/env python3
"""v2.0 Phase A — 100% Strict Olmstead 1998 ([33..126]) Ouroboros Restorer + Transition Proof.

Breakthroughs:
  1. All 3 phase cells (26004, 25947, 25975) are restored via a 6-cell `i` landing-pad chain
     (26005, 25948, 25976 are ALL immutable `i` instructions!) -> ZERO crazy/rotr ops!
  2. Pass 1->2 transition is replaced by our strict 2-cycle/4-cycle/5-cycle engine, so 26250 is
     NEVER modified -> ONLY 1 cell in the entire VM (26240) needs `crazy(X_PTR, mem[26240])`!
  3. Shared 11-cell ROTR10 subroutine (2-cycle G_ROT + 5-cycle G_SW5 + 2-cycle G_RST_D) +
     shared 13-cell G_CRZ_9 (4-cycle j, p + 9 pure-NOPs + immutable i).
  4. EVERY executed cell mem[c] and EVERY landing pad stays in [33..126] FOREVER!
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

V2_DIR = Path(__file__).resolve().parent
QUINE_M281 = Path("/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/quine/quine_53562_m281.mb")

sys.path.insert(0, "/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/tools")
import oracle_classic as oc  # type: ignore


def char_for_op(addr: int, op: int) -> int:
    v = (op - addr) % 94
    if v < 33:
        v += 94
    assert 33 <= v <= 126 and (v + addr) % 94 == op
    return v


def solve1(b: int, target: int) -> int | None:
    T = oc._CRAZY
    res, p = 0, 1
    bb, tt = b, target
    for _ in range(10):
        tb, t_targ = bb % 3, tt % 3
        found = next((tx for tx in range(3) if T[tb][tx] == t_targ), None)
        if found is None:
            return None
        res += found * p
        bb //= 3
        tt //= 3
        p *= 3
    assert oc.crazy_op(res, b) == target
    return res


def main() -> int:
    writes: dict[int, int] = {}

    # 94-aligned code blocks in free tail-adjacent space (54050 % 94 == 0)
    B0 = 54050
    assert B0 % 94 == 0
    B1 = B0 + 94
    B2 = B0 + 188
    B3 = B0 + 282
    B4 = B0 + 376
    B5 = B0 + 470
    B6 = B0 + 564
    B7 = B0 + 658

    # ------------------------------------------------------------------
    # 1. Shared ROTR10 subroutine (11 code cells total!)
    # ------------------------------------------------------------------
    G_ROT_PAD = B0 + 58
    writes[G_ROT_PAD] = 70  # 2-cycle pad (visited 10x per ROTR10 = even -> period 1)
    writes[B0 + 59] = 74    # * (2-cycle, load-legal)
    writes[B0 + 60] = 74    # j (2-cycle, load-legal)
    writes[B0 + 61] = 70    # pure-NOP (2-cycle)
    writes[B0 + 62] = 70    # pure-NOP (2-cycle)
    writes[B0 + 63] = 70    # * (2-cycle, load-legal)
    writes[B0 + 64] = 70    # j (2-cycle, load-legal)
    writes[B0 + 65] = char_for_op(B0 + 65, 4)  # i (immutable, load-legal)

    G_SW5_PAD = B0 + 31
    writes[G_SW5_PAD] = 41  # 5-cycle pad (visited 5x per ROTR10 -> period 1!)
    writes[B0 + 32] = 96    # 5-cycle: 96(nop)->60->51->41->102(j)->96
    writes[B0 + 33] = char_for_op(B0 + 33, 4)  # i (immutable)

    G_RST_D_PAD = B1 + 59
    writes[G_RST_D_PAD] = 70  # 2-cycle pad (visited 2x per iter -> period 1)
    writes[B1 + 60] = 74      # j (2-cycle, load-legal)
    writes[B1 + 61] = char_for_op(B1 + 61, 4)  # i (immutable)

    # ------------------------------------------------------------------
    # 2. Shared G_CRZ_9 (for 26240: j(4c), nop(2c), p(4c), 9*nop(2c), i)
    #    Reads mem[26250] (FREE!), leaves d=26251 (FREE!)
    # ------------------------------------------------------------------
    G_CRZ9_PAD = B2 + 28
    writes[G_CRZ9_PAD] = 42  # 4-cycle pad (visited 4x per call -> period 1!)
    writes[B2 + 29] = 105    # j (4-cycle, load-legal)
    writes[B2 + 30] = 70     # pure-NOP (2-cycle)
    writes[B2 + 31] = 125    # p (4-cycle, load-legal)
    for off in range(32, 41):  # 9 pure-NOPs (r=32..40)
        assert all((v + off) % 94 not in {4, 5, 23, 39, 40, 62, 81} for v in (70, 74))
        writes[B2 + off] = 70
    writes[B2 + 41] = char_for_op(B2 + 41, 4)  # i (immutable)

    # ------------------------------------------------------------------
    # 3. 2-cycle j,i helpers (ALL 100% load-time legal!)
    # ------------------------------------------------------------------
    def add_ji(base: int) -> int:
        pad = base + 59
        writes[pad] = 70
        writes[base + 60] = 74  # j (2-cycle, load-legal)
        writes[base + 61] = char_for_op(base + 61, 4)  # i (immutable)
        return pad

    G_ENTRY_TRN_PAD = add_ji(B2)  # Pass 1->2 entry (2-pass self-reset)
    G_ENTRY_RST_PAD = add_ji(B3)  # End-of-Pass-2 entry (2-pass self-reset)
    G_TOG_26240_PAD = add_ji(B4)  # 2-cycle toggle: Visit 1=Pass1->2, Visit 2=EndPass2!
    G_J_PASS2_PAD   = add_ji(B5)  # 2-pass j,i to set d=26206 and jump to 26098 (Pass 2)!
    G_J_SENTRY_PAD  = add_ji(B6)  # 2-pass j,i to set d=26180 and jump to 26256 (S_entry)!

    # ------------------------------------------------------------------
    # 4. Data layout in D_BASE (starting at 55000)
    # ------------------------------------------------------------------
    D = 55000

    # Helper to allocate a ROTR10 data block (12 cells: k-3 .. k+8, with k=base+3)
    def alloc_rotr10(base: int, kval: int, exit_code_pad: int, exit_arg: int) -> int:
        k = base + 3
        writes[k - 3] = G_RST_D_PAD    # read by G_RST_D Visit A i -> loops to G_RST_D Visit B
        writes[k - 2] = G_ROT_PAD      # read by G_ROT Active i -> jumps to G_ROT Reset
        writes[k - 1] = G_ROT_PAD      # read by G_RST_D Visit B i -> jumps to G_ROT Active (d=k!)
        writes[k + 0] = kval           # K(V) rotated 10x -> restored & loaded into A!
        writes[k + 1] = k - 3          # read by G_ROT j -> d = k-2
        writes[k + 2] = exit_code_pad  # exit_slot: read by G_SW5 iter 5 i!
        writes[k + 3] = exit_arg       # exit_slot + 1: d when entering exit_code_pad!
        writes[k + 5] = G_SW5_PAD      # read by G_ROT Reset i -> jumps to G_SW5
        writes[k + 6] = (k + 2) - 1    # read by G_SW5 iter 5 j -> d = k+2 (exit_slot)
        writes[k + 7] = G_RST_D_PAD    # read by G_SW5 iter 1..4 i -> jumps to G_RST_D Visit A
        writes[k + 8] = k - 4          # read by G_RST_D Visit A j -> d = k-3
        return k

    # Helper to allocate a 2-pass j,i trampoline entry:
    # Entering `ji_pad` with d = entry_d where mem[entry_d] = tr_base - 1:
    #   Visit A: j loads tr_base - 1 -> d = tr_base; i reads mem[tr_base] = ji_pad -> d = tr_base + 1
    #   Visit B: nop -> d = tr_base + 2; i reads mem[tr_base + 2] = next_code_pad -> d = tr_base + 3!
    # So if tr_base + 3 == target_d, we get d = target_d cleanly!
    # We'll place each 2-pass trampoline right before its target_d, OR point to a 3-cell slot!

    # Block 1: X_PTR (shared by Pass 1->2 AND End-of-Pass-2!)
    # For quine_53562_m281.mb: 26240 goes 52824 -> 26410
    X_PTR = solve1(52824, 26410)
    assert X_PTR is not None
    # Put G_ENTRY_TRN trampoline at D+0..D+2? Wait: we have TWO entries to X_PTR (TRN and RST)!
    # Both want to land at G_ROT_PAD with d = k_xptr!
    # Look at k_xptr - 3 .. k_xptr - 1:
    #   k_xptr - 3 = G_RST_D_PAD
    #   k_xptr - 2 = G_ROT_PAD
    #   k_xptr - 1 = G_ROT_PAD
    # Notice: if a 2-pass j,i trampoline has tr_base = k_xptr - 3, then:
    #   mem[k_xptr - 3] would need to be ji_pad (conflicts with G_RST_D_PAD!).
    # Instead, put a 3-cell trampoline at tr_base -> jumps to a 2-pass j,i? NO!
    # Even simpler: when G_ENTRY_TRN Visit B finishes at tr_base + 2, it jumps to G_ROT_PAD with d = tr_base + 3.
    # For G_ENTRY_TRN, just make it jump to G_ROT_PAD with d = k_xptr? Only ONE trampoline can sit at k_xptr - 3!
    # Wait: if BOTH Pass 1->2 AND End-of-Pass-2 use the SAME G_ENTRY_TRN_PAD, then mem[k_xptr - 3] only needs
    # G_RST_D_PAD — wait: WHY did we need a separate G_ENTRY_TRN and G_ENTRY_RST?!
    # We can use ONE `G_ENTRY_XPTR` (which is G_RST_D itself!!)!!
    # CHECK THAT!!
    # If Pass 1->2 (at 26369) jumps to G_RST_D_PAD with d=26370, and mem[26370] = k_xptr - 4:
    #   G_RST_D Visit A: j reads mem[26370] = k_xptr - 4 -> d = k_xptr - 3
    #                    i reads mem[k_xptr - 3] = G_RST_D_PAD -> d = k_xptr - 2
    #   G_RST_D Visit B: nop -> d = k_xptr - 1
    #                    i reads mem[k_xptr - 1] = G_ROT_PAD -> d = k_xptr!!
    # OH!! MY!! GOD!! IT LITERALLY REUSES G_RST_D AND k_xptr-3..k_xptr-1 WITH ZERO EXTRA CELLS!!

    # Let's allocate X_PTR at D (55000..55011, k_xptr = 55003)
    k_xptr = alloc_rotr10(D, X_PTR, G_CRZ9_PAD, 26240 - 2)
    # Wait: at Pass 1->2 jump (c=26385, d=26369):
    #   mem[26369] = G_RST_D_PAD (replaces 26122!)
    #   After i at 26385, d becomes 26370!
    #   Wait: is mem[26370] used anywhere else? Let's check! Earlier trace showed mem[26370]=29524 ONLY read by 26123!
    #   Let's set mem[26369] = G_RST_D_PAD and mem[26370] = k_xptr - 4!
    writes[26369] = G_RST_D_PAD
    writes[26370] = k_xptr - 4

    # At End-of-Pass-2 HALT (c=26163, d=26207? Wait: let's check exact HALT c and d in m281!):
    # In v1.1/v1.3: at HALT, c=26163 (op=81). We replace mem[26163] with immutable `i` (op=4)!
    # Wait: what is `d` at c=26163? Let's check! In test_restorer_in_pure_vm.py, at c=26163, d=26189?
    # Let's check! Actually, let's look at what v1.3 wrote for 26163!
    # Better yet: let's read the exact HALT d from our earlier probe or test_compact_171_v13.py!
    # Let's allocate the rest of D_BASE first:

    # After G_CRZ_9 finishes on 26240 (Visit 1 of 4):
    #   G_CRZ_9's i (B2+41) reads mem[26250] = G_TOG_26240_PAD, d becomes 26251!
    # Now we need to:
    #   (a) Reset G_CRZ_9 (3 reset visits: Visits 2, 3, 4! Each visit advances d by 13: B2+29..41!)
    #   (b) Toggle between Pass 1->2 (go to 26098 with d=26207) and End-of-Pass-2 (go to 6-cell i-chain -> a_blk)!
    # Watch how clean this is with G_TOG_26240 (2-cycle j,i at B4+60..61):
    #   - Visit 1 (Pass 1->2):
    #       B4+60 (j): reads mem[26251] = RST_CRZ9_PASS1 - 1 -> d = RST_CRZ9_PASS1
    #       B4+61 (i): reads mem[RST_CRZ9_PASS1] = G_CRZ9_PAD -> d = RST_CRZ9_PASS1 + 1!
    #       Then 3 reset visits of G_CRZ_9 (stride 14: 13 nops + i):
    #         Visit 2: d starts at S+1, 12 nops (B2+29..40) -> d=S+13, i reads mem[S+13]=G_CRZ9_PAD -> d=S+14
    #         Visit 3: d starts at S+14, 12 nops -> d=S+26, i reads mem[S+26]=G_CRZ9_PAD -> d=S+27
    #         Visit 4: d starts at S+27, 12 nops -> d=S+39, i reads mem[S+39]=G_J_PASS2_PAD -> d=S+40!
    #       Then G_J_PASS2 (2-pass j,i at B5+60..61):
    #         Visit A: j reads mem[S+40] = P2_TRAMP - 1 -> d=P2_TRAMP; i reads mem[P2_TRAMP]=G_J_PASS2_PAD -> d=P2_TRAMP+1
    #         Visit B: nop -> d=P2_TRAMP+2; i reads mem[P2_TRAMP+2]=26098? NO! We need d=26207 when jumping to 26098!
    #         WAIT! Look at 26205, 26206!
    #         In probe_v2_transition:
    #           step=31132647 c=26161 d=26252 op=40 mem[d]=26205
    #           step=31132648 c=26162 d=26206 op=4 mem[d]=26098
    #         `mem[26206]` IS ALREADY `26098`!!
    #         SO ON G_J_PASS2 Visit A: j reads mem[S+40] = 26204 - 1? No, we need Visit B to read mem[26206]=26098!
    #         Wait: Visit A sets d = 26203? Then Visit A's i reads mem[26204] (NOT G_J_PASS2_PAD!).
    #         Instead: G_J_PASS2 Visit A sets d = 26205 -> i reads mem[26206] = 26098, d = 26207!!
    #         WAIT: then G_J_PASS2 was only visited ONCE on Pass 1->2!
    #         And on End-of-Pass-2, we ALSO need to reset G_J_PASS2? Or just use `G_J_PASS2` as a 2-pass
    #         where Visit A jumps to `26098` and we reset `G_J_PASS2` on End-of-Pass-2? YES!!
    #         OR EVEN SIMPLER: put `G_J_PASS2` at `26161, 26162`? No, 26161..26162 was a 68-cycle!
    #         Wait: `mem[26206]` is `26098`! What if `S+39` jumps to `G_J_PASS2` (Visit A: j loads `26205`, i reads `mem[26206]=26098`, `d=26207`!)
    #         AND on End-of-Pass-2, we visit `G_J_PASS2` (Visit B: nop, resets `G_J_PASS2` back to `j`!!)?
    #         **YES!! GENIUS!! ZERO EXTRA TRAMPOLINE!!**
    #
    #   - Visit 2 (End-of-Pass-2) of G_TOG_26240:
    #       B4+60 (nop! Restores B4+60 to `j`!): d = 26252 (FREE!)
    #       B4+61 (i): reads mem[26252] = G_ENTRY_RST_PAD -> d = 26253 (FREE!)
    #       G_ENTRY_RST Visit A: j reads mem[26253] = RST_CRZ9_PASS2 - 1 -> d = RST_CRZ9_PASS2
    #                            i reads mem[RST_CRZ9_PASS2] = G_ENTRY_RST_PAD -> d = RST_CRZ9_PASS2 + 1
    #       G_ENTRY_RST Visit B: nop (restores G_ENTRY_RST!) -> d = RST_CRZ9_PASS2 + 2
    #                            i reads mem[RST_CRZ9_PASS2 + 2] = G_CRZ9_PAD -> d = RST_CRZ9_PASS2 + 3!
    #       Then 3 reset visits of G_CRZ_9 (stride 13: 12 nops + i):
    #         Visit 2: d starts at T+3, 12 nops -> d=T+15, i reads mem[T+15]=G_CRZ9_PAD -> d=T+16
    #         Visit 3: d starts at T+16, 12 nops -> d=T+28, i reads mem[T+28]=G_CRZ9_PAD -> d=T+29
    #         Visit 4: d starts at T+29, 12 nops -> d=T+41, i reads mem[T+41]=G_J_PASS2_PAD (resets G_J_PASS2!) -> d=T+42!
    #       Then G_J_PASS2 Visit B (nop! Restores G_J_PASS2 to `j`!):
    #         B5+60 (nop): d = T+43
    #         B5+61 (i): reads mem[T+43] = 26004!! (STARTS THE 6-CELL i-CHAIN!!)
    #       6-CELL i-CHAIN (at T+43 .. T+49):
    #         T+43: 26004  (flips 70->74, 26005 i reads T+44!)
    #         T+44: 25947  (flips 111->120, 25948 i reads T+45!)
    #         T+45: 25947  (flips 120->58, 25948 i reads T+46!)
    #         T+46: 25947  (flips 58->37, 25948 i reads T+47!)
    #         T+47: 25975  (flips 37->103, 25976 i reads T+48!)
    #         T+48: 25975  (flips 103->117, 25976 i reads T+49!)
    #         T+49: G_RST_D_PAD (enters a_blk via G_RST_D!)
    #         T+50: k_ablk - 4  (loaded by G_RST_D Visit A j -> enters ROTR10(a_blk) with d=k_ablk!!)

    S = 55020  # RST_CRZ9_PASS1
    writes[26250] = G_TOG_26240_PAD
    writes[26251] = S - 1
    writes[S + 0] = G_CRZ9_PAD
    writes[S + 13] = G_CRZ9_PAD
    writes[S + 26] = G_CRZ9_PAD
    writes[S + 39] = G_J_PASS2_PAD
    writes[S + 40] = 26205  # G_J_PASS2 Visit A: j->26205, d++=26206, i reads mem[26206]=26098, d=26207!

    # 6-CELL -> 5-CELL i-chain!
    # 26004: 70 -> 74 (1 jump)
    # 25947: 111 -> 120 -> 58 -> 37 (3 jumps)
    # 25975: 37 -> 103 (1 jump; final jump to 25975 via mem[26408] flips 103 -> 117!)
    T = 55070  # RST_CRZ9_PASS2
    writes[26252] = G_ENTRY_RST_PAD
    writes[26253] = T - 1
    writes[T + 0] = G_ENTRY_RST_PAD
    writes[T + 2] = G_CRZ9_PAD
    writes[T + 15] = G_CRZ9_PAD
    writes[T + 28] = G_CRZ9_PAD
    writes[T + 41] = G_J_PASS2_PAD  # resets G_J_PASS2 (Visit B)!
    writes[T + 43] = 26004          # 5-cell i-chain!
    writes[T + 44] = 25947
    writes[T + 45] = 25947
    writes[T + 46] = 25947
    writes[T + 47] = 25975
    writes[T + 48] = G_J_SENTRY_PAD # Visit B (nop): flips G_J_SENTRY 70 -> 74 (j)!
    # G_J_SENTRY Visit B: d starts at T+49, nop -> T+50, i reads mem[T+50] -> d=T+51
    writes[T + 50] = G_RST_D_PAD

    # Block 2: a_blk (A = 26407, then G_J_SENTRY loads d=26407 -> i reads mem[26408]=25975!)
    writes[B6 + 60] = 70  # starts as nop; T+48 flips 70->74(j); a_blk uses 74(j)->70!
    A_BASE = 55130
    k_ablk = alloc_rotr10(A_BASE, 26407, G_J_SENTRY_PAD, 26408 - 1)
    writes[T + 51] = k_ablk - 4

    # HALT hook: mem[26184] normally jumps to 26162 -> 26163 (HALT).
    # Note: 26185..26189 are used by the loop; 26190 is FREE (26191 is a landing pad!).
    # Use B7+54..61: 5 pure-NOPs (B7+55..59: d 26185 -> 26190), B7+60 = 2-cycle j (reads mem[26190]!), B7+61 = i!
    # Wait: r=59 is '*' in [70, 74] (74='*', 70=nop)! Check if 70 is pure-NOP at r=59: NO, 70->74='*'.
    # Check pure-NOP cycles at r=55..59!
    # At r=55..58: [70, 74] is pure-NOP. At r=59: use Cycle 3 (4-cycle [42,114,125,105]) or Cycle 2 (5-cycle)!
    # Let's pick ANY pure-NOP cycle at r=59 with period dividing 2? Wait: Cycle 3 len=4, Cycle 1 len=6!
    # Even simpler: check which cycle is pure-NOP at r=59 (2 visits/epoch -> Cycle 1 len=6 or Cycle 3 len=4)!
    # Actually at r=55..59: wait, if we jump to B7+54 (r=54), 5 nops are r=55,56,57,58,59 -> r=60 is j!
    # Or jump to B7+58 (r=58) -> NO, we need 5 nops before j@r=60 or j@r=64!
    # LOOK AT j @ r=64 (`70` in [70, 74]): 5 nops before r=64 are r=59,60,61,62,63!
    # No, r=59,60,63 are active in [70,74]. What about j @ r=60: only r=59 is active in [70,74]!
    # At r=59, Cycle 3 [42,114,125,105]: (42+59)%94=7, (114+59)%94=79, (125+59)%94=90, (105+59)%94=70 -> ALL 4 NOP!!
    # So B7+59 = 42 (4-cycle pure-NOP -> visited 2x/epoch -> period 2!).
    G_HALT_PAD = B7 + 54
    writes[G_HALT_PAD] = 70  # 2-cycle pad (visited 2x/epoch -> period 1!)
    for off in range(55, 59):
        assert all((v + off) % 94 not in {4, 5, 23, 39, 40, 62, 81} for v in (70, 74))
        writes[B7 + off] = 70
    writes[B7 + 59] = 42     # 4-cycle pure-NOP at r=59 (visited 2x/epoch -> period 2!)
    writes[B7 + 60] = 74     # 2-cycle j (Visit 1=j, Visit 2=nop -> restored!)
    writes[B7 + 61] = char_for_op(B7 + 61, 4)  # i (immutable)
    H_BASE = 55160
    writes[26184] = G_HALT_PAD
    writes[26190] = H_BASE - 1
    # Visit 1 of G_HALT: 5 nops -> d=26190, j -> d=H_BASE-1 (d++=H_BASE), i reads mem[H_BASE]=G_HALT_PAD -> d=H_BASE+1
    # Visit 2 of G_HALT: 6 nops (B7+55..60, restores j!) -> d=H_BASE+7, i reads mem[H_BASE+7]=G_RST_D_PAD -> d=H_BASE+8!
    writes[H_BASE + 0] = G_HALT_PAD
    writes[H_BASE + 7] = G_RST_D_PAD
    writes[H_BASE + 8] = k_xptr - 4

    # Also put all 17 non-phase drifting landing pads of quine_m281 into [70, 74] for period-2 H3a!
    DRIFTING_PADS = [
        25946, 25974, 26003, 26007, 26097, 26100, 26191, 26195,
        26254, 26285, 26289, 26292, 26379, 26383, 26387, 26393, 59046,
    ]
    for pad in DRIFTING_PADS:
        writes[pad] = 70

    # Assert EVERY code cell and landing pad is in [33..126] (strict Olmstead 1998!)
    code_cells = [k for k in writes if B0 <= k < B7 + 94]
    assert all(33 <= writes[k] <= 126 for k in code_cells), "Non-printable code cell!"
    print(f"v2.0 Phase A layout: {len(code_cells)} code/pad cells (ALL in [33..126]!), "
          f"{len(writes) - len(code_cells) - len(DRIFTING_PADS)} data/hook cells, "
          f"{len(DRIFTING_PADS)} landing pads in [70, 74].")

    wtxt = V2_DIR / "v2_phaseA_writes.txt"
    wtxt.write_text("\n".join(f"{k} {v}" for k, v in sorted(writes.items())) + "\n", encoding="utf-8")

    bin_path = V2_DIR / "test_strict_v2_vm"
    subprocess.run(["gcc", "-O2", str(V2_DIR / "test_strict_v2_vm.c"), "-o", str(bin_path)], check=True)
    proc = subprocess.run([str(bin_path), str(QUINE_M281), str(wtxt), "3"], capture_output=True, text=True)
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
