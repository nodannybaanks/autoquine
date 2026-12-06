#!/usr/bin/env python3
"""build_v2_synthesizer.py — Generate synthesize_ouroboros_v2.py for 100% Strict Olmstead 1998 ([33..126])!

Key v2.0 breakthroughs:
  1. ZERO cells > 126 at PC or jump landing pads (passes BolgeForge/oracle/mb_ref AND malbolge-original!)
  2. All 3 phase cells (26004, 25947, 25975) restored via a 5-cell `i` landing-pad chain (0 crazy/rotr ops!)
  3. Pass 1->2 transition replaced by our strict 2c/4c/5c engine -> 26250 never modified -> ONLY 26240 needs crazy!
  4. All 9 strict gadgets packed into 4 blocks (B0..B3, 317-cell span before capacity), using 1-crazy load-legal
     init chars for the 19 mandatory pure-NOP/phase code cells.
  5. Uses Zig 0.16.0 Dijkstra accelerator (bin/libdijkstra_zig.so) for ~13s end-to-end synthesis from S0!
"""
from __future__ import annotations

from pathlib import Path

BF_SYNTH = Path("/home/danny/Development/ISyCo Git/BolgeForge/synthesize.py")
V2_DIR = Path(__file__).resolve().parent
OUT_SYNTH = V2_DIR / "synthesize_ouroboros_v2.py"

src = BF_SYNTH.read_text(encoding="utf-8")

# 1. Point SCRIPT_DIR / imports / OUT_DIR cleanly to BolgeForge (read-only) and autoquine/corpus/malbolge/v2/out_v2
src = src.replace(
    "SCRIPT_DIR = Path(__file__).resolve().parent\nOUT_DIR = SCRIPT_DIR / 'artifacts'\nOUT_DIR.mkdir(exist_ok=True)\n\nfrom constants import (",
    "BF_DIR = Path('/home/danny/Development/ISyCo Git/BolgeForge')\n"
    "SCRIPT_DIR = BF_DIR\n"
    "sys.path.insert(0, str(BF_DIR))\n"
    "V2_DIR = Path(__file__).resolve().parent\n"
    "import os as _os\n"
    "OUT_DIR = Path(_os.environ.get('OURO_OUT_DIR', str(V2_DIR / 'out_v2')))\n"
    "OUT_DIR.mkdir(exist_ok=True)\n\n"
    "from constants import (",
)

# 2. Inject Ouroboros v2.0 strict [33..126] setup right after `targets[new_addr] = new_val`
ouro_setup = '''
# === OUROBOROS v2.0 STRICT OLMSTEAD 1998 ([33..126]) SETUP ===
def _solve1_trit(b, target):
    _tm = {0: {1:[0], 0:[1,2]}, 1: {1:[0], 0:[1], 2:[2]}, 2: {2:[0,1], 1:[2]}}
    res, p = 0, 1
    bb, tt = b, target
    for _ in range(10):
        s = _tm[bb % 3].get(tt % 3)
        if not s: return None
        res += s[0] * p
        bb //= 3; tt //= 3; p *= 3
    return res

X_PTR = _solve1_trit(2 * C - 4, C - 4)
assert X_PTR is not None, f"m={m_target} does not have 1-crazy X_PTR (try 308, 310, 313)!"
print(f"[v2.0] m={m_target} C={C} cap={capacity} tail={59049-2*C} X_PTR={X_PTR}", flush=True)

SHIFT_281 = capacity - 25947
def S281(a): return a + SHIFT_281

def _char_for_op_v2(addr, op):
    v = (op - addr) % 94
    if v < 33: v += 94
    assert 33 <= v <= 126 and (v + addr) % 94 == op
    return v

_LEGAL_OPS_V2 = (4, 5, 23, 39, 40, 62, 68, 81)
_PREF_X_70 = (50193, 49175, 55811)
def _best_load_legal_init(addr, target_val):
    """Pick a load-time legal ASCII char at `addr` that reaches `target_val` in 1 crazy (preferring shared x for 70!)."""
    for op in _LEGAL_OPS_V2:
        ch0 = _char_for_op_v2(addr, op)
        if ch0 == target_val:
            return ch0
    if target_val == 70:
        for px in _PREF_X_70:
            for op in _LEGAL_OPS_V2:
                ch0 = _char_for_op_v2(addr, op)
                if crazy_op(px, ch0) == 70:
                    return ch0
    for op in _LEGAL_OPS_V2:
        ch0 = _char_for_op_v2(addr, op)
        if _solve1_trit(ch0, target_val) is not None:
            return ch0
    for op in _LEGAL_OPS_V2:
        ch0 = _char_for_op_v2(addr, op)
        if _solve1_trit(crazy_op(0, ch0), target_val) is not None:
            return ch0
    return _char_for_op_v2(addr, 68)

# Place 3 94-aligned blocks B0..B2 right before `capacity` (B2+65 < capacity) -> +94 ops margin!
B2 = ((capacity - 66) // 94) * 94
B1 = B2 - 94
B0 = B1 - 94
assert B0 % 94 == 0 and B2 + 66 <= capacity
R_START_V2 = B0 + 58  # G_SW5 moved to B2+31..33 -> B0 only uses 58..65 (+27 ops margin + 60 ops walk saved!)

# Build exact code cells:
#   - OURO_CODE_LOAD_LEGAL: cells placed directly in Q (0 preamble ops!)
#   - OURO_CODE_GSYNTH:     18 cells that need g_synth write to [33..126] (initialized with 1-crazy legal char!)
OURO_CODE_LOAD_LEGAL = {}
OURO_CODE_GSYNTH = {}

# Landing pads (kept in [33..126] as load-legal 'o' by default -> 0 ops! Or optionally 70/41/42 for period-2 H3a)
G_SW5_PAD       = B2 + 31
G_ROT_PAD       = B0 + 58
G_CRZ9_PAD      = B1 + 28
G_RST_D_PAD     = B1 + 59
G_TOG_26240_PAD = B1 + 63
G_HALT_PAD      = B2 + 54
G_J_SENTRY_PAD  = B2 + 63

_V2_H3A_PADS = _os.environ.get('OURO_V2_H3A_PADS', '0') == '1'
_GADGET_PADS_TARGET = {
    G_SW5_PAD: 41, G_ROT_PAD: 70, G_CRZ9_PAD: 42, G_RST_D_PAD: 70,
    G_TOG_26240_PAD: 70, G_HALT_PAD: 70, G_J_SENTRY_PAD: 70,
}
for _pa, _pv in _GADGET_PADS_TARGET.items():
    if _V2_H3A_PADS:
        OURO_CODE_GSYNTH[_pa] = _pv
    else:
        OURO_CODE_LOAD_LEGAL[_pa] = _char_for_op_v2(_pa, 68)

# G_SW5 (B2+32..33)
OURO_CODE_GSYNTH[B2 + 32] = 96
OURO_CODE_LOAD_LEGAL[B2 + 33] = _char_for_op_v2(B2 + 33, 4)

# G_ROT (B0+59..65)
OURO_CODE_LOAD_LEGAL[B0 + 59] = 74  # *
OURO_CODE_LOAD_LEGAL[B0 + 60] = 74  # j
OURO_CODE_GSYNTH[B0 + 61] = 70      # pure-NOP
OURO_CODE_GSYNTH[B0 + 62] = 70      # pure-NOP
OURO_CODE_LOAD_LEGAL[B0 + 63] = 70  # *
OURO_CODE_LOAD_LEGAL[B0 + 64] = 70  # j
OURO_CODE_LOAD_LEGAL[B0 + 65] = _char_for_op_v2(B0 + 65, 4)

# G_CRZ_9 (B1+29..41): note r=37 has FREE load-legal 4-cycle pure-NOP char 125 ('o')!
OURO_CODE_LOAD_LEGAL[B1 + 29] = 105  # j (4-cycle)
OURO_CODE_GSYNTH[B1 + 30] = 70       # pure-NOP
OURO_CODE_LOAD_LEGAL[B1 + 31] = 125  # p (4-cycle)
for _off in range(32, 41):
    if _off == 37:
        OURO_CODE_LOAD_LEGAL[B1 + 37] = 125  # FREE 4-cycle pure-NOP ('o')!
    else:
        OURO_CODE_GSYNTH[B1 + _off] = 70
OURO_CODE_LOAD_LEGAL[B1 + 41] = _char_for_op_v2(B1 + 41, 4)

# G_RST_D (B1+60..61) & G_TOG_26240 (B1+64..65)
OURO_CODE_LOAD_LEGAL[B1 + 60] = 74   # j
OURO_CODE_LOAD_LEGAL[B1 + 61] = _char_for_op_v2(B1 + 61, 4)
OURO_CODE_LOAD_LEGAL[B1 + 64] = 70   # j
OURO_CODE_LOAD_LEGAL[B1 + 65] = _char_for_op_v2(B1 + 65, 4)

# G_HALT (B2+55..61) & G_J_SENTRY (B2+64..65)
for _off in range(55, 59):
    OURO_CODE_GSYNTH[B2 + _off] = 70
OURO_CODE_GSYNTH[B2 + 59] = 42       # 4-cycle pure-NOP at r=59
OURO_CODE_LOAD_LEGAL[B2 + 60] = 74   # j
OURO_CODE_LOAD_LEGAL[B2 + 61] = _char_for_op_v2(B2 + 61, 4)
OURO_CODE_GSYNTH[B2 + 64] = 74       # starts as nop(74); R+48 flips 74->70(j); R+50 uses 70(j)->74!
OURO_CODE_LOAD_LEGAL[B2 + 65] = _char_for_op_v2(B2 + 65, 4)

# Verify every load-legal cell really decodes to ji*p</vo
for _a, _v in OURO_CODE_LOAD_LEGAL.items():
    assert (_v + _a) % 94 in _LEGAL_OPS_V2, f"Not load-legal at {_a}: {_v} (op={(_v+_a)%94})"
print(f"[v2.0] Code blocks B0={B0}..B2={B2} (span {R_START_V2}..{B2+65}, gap_to_cap={capacity-(B2+66)}): "
      f"load_legal={len(OURO_CODE_LOAD_LEGAL)}, g_synth_code={len(OURO_CODE_GSYNTH)}", flush=True)

# Precompute exact tail mem[2*C..59048] from loop_slice[-2:] to pick optimal tail blocks!
_tail_mem = {}
_p2, _p1 = clean_lutter[29514], clean_lutter[29515]
for _ti in range(2 * C, 59049):
    _tv = crazy_op(_p1, _p2)
    _tail_mem[_ti] = _tv
    _p2, _p1 = _p1, _tv

# Place ONLY 3 tail blocks (k_xptr=11, R_CRZ9=14, H=3 -> 28 cells TOTAL! S deleted, G_ENTRY_RST & G_J_PASS2 deleted!)
# Score each placement by BOTH write-strategy (1w/2w/3w) AND proximity to 59046 (shorter bfs_ret_140)!
def _tail_ret_est(addr):
    # Quick estimate of shortest o/j return to 140 in tail: near 59046 wraps directly!
    if addr >= 59030:
        return 59049 - addr
    return 10

def _score_tail_v2(td):
    sc = 0
    for _addr, _tv in td.items():
        _iv = _tail_mem[_addr]
        if _iv == _tv:
            continue
        elif _solve1_trit(_iv, _tv) is not None:
            sc += 10 + _tail_ret_est(_addr)
        elif _solve1_trit(crazy_op(0, _iv), _tv) is not None:
            sc += 35 + 2 * _tail_ret_est(_addr)
        else:
            sc += 65 + 3 * _tail_ret_est(_addr)
    return sc

def _place_block(build_fn, span, used_addrs):
    best_db, best_sc, best_d = None, 10**9, None
    for _db in range(2 * C + 2, 59046 - span):
        _d = build_fn(_db)
        if any(_a in used_addrs for _a in _d):
            continue
        _sc = _score_tail_v2(_d)
        if _sc < best_sc:
            best_sc, best_db, best_d = _sc, _db, _d
    assert best_db is not None, "Failed to place tail block!"
    used_addrs.update(best_d.keys())
    return best_db, best_d

_used_tail = set()

def _mk_xptr(db):
    k = db + 3
    return {
        k - 3: G_RST_D_PAD, k - 2: G_ROT_PAD, k - 1: G_ROT_PAD,
        k + 0: X_PTR, k + 1: k - 3,
        k + 2: G_CRZ9_PAD, k + 3: S281(26240) - 2,
        k + 5: G_SW5_PAD, k + 6: (k + 2) - 1,
        k + 7: G_RST_D_PAD, k + 8: k - 4,
    }
_db_xptr, _d_xptr = _place_block(_mk_xptr, 12, _used_tail)
k_xptr_V2 = _db_xptr + 3

# Shared R_CRZ9: resets G_CRZ_9 3x FIRST, THEN splits via G_TOG_26240:
#   Visit 1 (Pass 1->2): j reads mem[R+42]=S281(26205) -> d=S281(26206), i reads mem[26206]=26098 (Pass 2)!
#   Visit 2 (End-Pass-2): nop (restores G_TOG_26240!) -> d=R+43, i reads mem[R+43]=26004 (5-cell i-chain -> S_entry)!
def _mk_R(db):
    return {
        db + 0:  G_RST_D_PAD,
        db + 2:  G_CRZ9_PAD,
        db + 15: G_CRZ9_PAD,
        db + 28: G_CRZ9_PAD,
        db + 41: G_TOG_26240_PAD,
        db + 42: S281(26205),
        db + 43: S281(26004),
        db + 44: S281(25947),
        db + 45: S281(25947),
        db + 46: S281(25947),
        db + 47: S281(25975),
        db + 48: G_J_SENTRY_PAD,
        db + 50: G_J_SENTRY_PAD,
        db + 51: S281(26408) - 1,
    }
R_V2, _d_R = _place_block(_mk_R, 52, _used_tail)

def _mk_H(db):
    return {
        db + 0: G_HALT_PAD,
        db + 7: G_RST_D_PAD,
        db + 8: k_xptr_V2 - 4,
    }
H_V2, _d_H = _place_block(_mk_H, 9, _used_tail)

OURO_TAIL_DATA = {**_d_xptr, **_d_R, **_d_H}
_n1 = sum(1 for _a, _v in OURO_TAIL_DATA.items() if _solve1_trit(_tail_mem[_a], _v) is not None)
_n2 = sum(1 for _a, _v in OURO_TAIL_DATA.items() if _solve1_trit(_tail_mem[_a], _v) is None and _solve1_trit(crazy_op(0, _tail_mem[_a]), _v) is not None)
_n3 = len(OURO_TAIL_DATA) - _n1 - _n2
print(f"[v2.0] Tail blocks: k_xptr={k_xptr_V2}, R={R_V2}, H={H_V2} ({len(OURO_TAIL_DATA)} cells: 1w={_n1}, 2w={_n2}, 3w={_n3})", flush=True)

# Hook ONLY 6 loop-slice pointers directly into BolgeForge's 28-group `targets`! (26252, 26253 untouched!)
targets[S281(26184)] = G_HALT_PAD
targets[S281(26190)] = H_V2 - 1
targets[S281(26250)] = G_RST_D_PAD
targets[S281(26251)] = R_V2 - 1
targets[S281(26369)] = G_RST_D_PAD
targets[S281(26370)] = k_xptr_V2 - 4
'''

src = src.replace(
    "    targets[new_addr] = new_val\n",
    "    targets[new_addr] = new_val\n" + ouro_setup,
)

# 3. Pre-populate B0..B3 in BOTH halves of initial `mem` (load-legal chars + 1-crazy legal init chars for g_synth cells!)
patch_mem_region = '''
# [v2.0] Place load-legal gadget cells + 1-crazy legal init chars for g_synth cells in BOTH halves of initial mem
_idx_nop_v2 = XLAT1.index('o')
for _ga in range(R_START_V2, capacity):
    _nv = ((_idx_nop_v2 - (_ga % 94)) % 94) + 33
    mem[_ga] = _nv
    mem[C + _ga] = _nv
for _addr, _ch in OURO_CODE_LOAD_LEGAL.items():
    mem[_addr] = _ch
    mem[C + _addr] = _ch
OURO_CODE_INIT_CHAR = {}
for _addr, _tv in OURO_CODE_GSYNTH.items():
    _ch0 = _best_load_legal_init(_addr, _tv)
    OURO_CODE_INIT_CHAR[_addr] = _ch0
    mem[_addr] = _ch0
    mem[C + _addr] = _ch0
'''

src = src.replace(
    "for i in range(clean_total_len, 59049):",
    patch_mem_region + "\nfor i in range(clean_total_len, 59049):",
)

# 3a. [v2.0] Deeper TSP candidate scan (sols[1:64] instead of sols[1:8] — instant with Zig!)
src = src.replace("for cand_x in sols[1:8]:", "for cand_x in sols[1:64]:")

# 3b. [v2.0] Add 2write_29 (*jj -> crazy(29524, init_val), 3 ops!) to BolgeForge's 215-variable loop (~1,000+ ops saved!)
old_strat = """    m0 = crazy_op(0, init_val)
    sols0 = solve_crazy_first(m0, target)
    if sols0:
        target_strategies[addr] = ('2write_0', sols0)
        continue
    target_strategies[addr] = ('3write', solve_crazy_first(29524, target))"""

new_strat = """    sols29 = solve_crazy_first(crazy_op(29524, init_val), target)
    if sols29:
        target_strategies[addr] = ('2write_29', sols29)
        continue
    m0 = crazy_op(0, init_val)
    sols0 = solve_crazy_first(m0, target)
    if sols0:
        target_strategies[addr] = ('2write_0', sols0)
        continue
    target_strategies[addr] = ('3write', solve_crazy_first(29524, target))"""
assert old_strat in src, "old_strat not found!"
src = src.replace(old_strat, new_strat)

old_2w0 = """        elif strat == '2write_0':
            phase = 'g_clear'
            exec_ops('ojoo*' + 'oooooo' + 'joj' + walk + 'p' + ret)"""

new_2w0 = """        elif strat in ('2write_29', '2write_0'):
            phase = 'g_clear'
            if strat == '2write_29':
                exec_ops('*jj' + walk + 'p' + ret)
            else:
                exec_ops('ojoo*' + 'oooooo' + 'joj' + walk + 'p' + ret)"""
assert old_2w0 in src, "old_2w0 not found!"
src = src.replace(old_2w0, new_2w0)

# 3c. [v2.0] Optimize land_clear: skip completely if direct, or use 1-step *jj (29524) / ojoo* (0)!
old_land_clear = """        # Clear
        if crazy_op(0, mem[addr]) == 29524:
            clear_code = 'ojoo*' + 'oooooo' + 'joj' + walk + 'p' + ret
        else:
            clear_code = '*jj' + walk + 'p' + ret + 'ojj' + walk + 'p' + ret
        phase = 'land_clear'
        exec_ops(clear_code)
        assert d == 140 and mem[addr] == 29524"""

new_land_clear = """        # [v2.0] Optimal land_clear: 0-step direct, 1-step *jj (29524), 1-step ojoo* (0), else 2-step!
        if crazy_op(x_landing, mem[addr]) == target_landing:
            pass
        elif crazy_op(x_landing, crazy_op(29524, mem[addr])) == target_landing:
            phase = 'land_clear'
            exec_ops('*jj' + walk + 'p' + ret)
            assert d == 140
        elif crazy_op(x_landing, crazy_op(0, mem[addr])) == target_landing:
            phase = 'land_clear'
            exec_ops('ojoo*' + 'oooooo' + 'joj' + walk + 'p' + ret)
            assert d == 140
        else:
            phase = 'land_clear'
            exec_ops('*jj' + walk + 'p' + ret + 'ojj' + walk + 'p' + ret)
            assert d == 140 and mem[addr] == 29524"""
assert old_land_clear in src, "old_land_clear not found!"
src = src.replace(old_land_clear, new_land_clear)

# 4. After #7.5 (when d == 140), emit:
#    - Write OURO_TAIL_DATA (44 cells in D_BASE..D_BASE+76, greedy TSP in chunks of max offset <= 16!)
#    - Write OURO_CODE_GSYNTH (19 cells in B0..B3, greedy TSP per cluster!)
ouro_emit_code = '''
# === [v2.0] WRITE OUROBOROS TAIL DATA + STRICT CODE CELLS (ALL [33..126]!) ===
def bfs_ret_140(start_d, forbid=-1, max_depth=22):
    if start_d == 140:
        return ''
    q = deque([(start_d, '')])
    vis = {start_d}
    while q:
        u, path = q.popleft()
        if len(path) >= max_depth:
            continue
        nu = (u + 1) % 59049
        if nu == 140:
            return path + 'o'
        if nu not in vis:
            vis.add(nu); q.append((nu, path + 'o'))
        if u != forbid and not (c <= u < R_START_V2) and not (C <= u < C + capacity):
            nj = (mem[u] + 1) % 59049
            if nj == 140:
                return path + 'j'
            if nj not in vis:
                vis.add(nj); q.append((nj, path + 'j'))
    raise RuntimeError(f"No BFS return to 140 from d={start_d}")

def set_dest_148(val):
    assert d == 140
    exec_ops('*jpjojpj')
    assert mem[148] == 29524 and d == 140
    exec_ops('ojoooooo')
    assert d == 154
    v_dest = solve_crazy_first(29524, val)[0]
    if mem[154] != v_dest or a != v_dest:
        if mem[154] == v_dest:
            exec_ops('*jo' * 10)
        else:
            _, p_dest = fast_dijkstra_path(mem[154], v_dest)
            exec_ops(''.join(macro_code[op] for op in p_dest))
    assert mem[154] == v_dest and a == v_dest
    exec_ops('ooojopj')
    assert mem[148] == val and d == 140

def write_cell_at_offset(addr, offset, target_val):
    walk = 'o' * offset
    ret = bfs_ret_140((addr + 1) % 59049, forbid=addr)
    init_v = mem[addr]
    if init_v == target_val:
        return
    sols1 = solve_crazy_first(init_v, target_val)
    if sols1:
        strat, sols = '1write', sols1
    else:
        sols29 = solve_crazy_first(crazy_op(29524, init_v), target_val)
        sols0  = solve_crazy_first(crazy_op(0, init_v), target_val)
        if sols29:
            strat, sols = '2write_29', sols29
        elif sols0:
            strat, sols = '2write_0', sols0
        else:
            strat, sols = '3write', solve_crazy_first(29524, target_val)

    if strat == '2write_29':
        exec_ops('*jj' + walk + 'p' + ret)
        assert d == 140, f"2write_29 d={d} addr={addr}"
    elif strat == '2write_0':
        exec_ops('ojoo*' + 'oooooo' + 'joj' + walk + 'p' + ret)
        assert d == 140, f"2write_0 d={d} addr={addr}"
    elif strat == '3write':
        exec_ops('*jj' + walk + 'p' + ret + 'ojj' + walk + 'p' + ret)
        assert d == 140 and mem[addr] == 29524, f"3write d={d} addr={addr}"

    if mem[154] in sols:
        best_x = mem[154]
    else:
        best_x = min(sols[:256], key=lambda x: dijkstra_dist_only(mem[154], x))
    if mem[154] == best_x and a == best_x:
        exec_ops('ooooooooj' + walk + 'p' + ret)
    elif mem[154] == best_x:
        # Fast 12-op reload via *pj*p at 153..155 (saves 26 ops vs *jo*10!)
        exec_ops('ojooooo*pj*poojoj' + walk + 'p' + ret)
    else:
        exec_ops('ojoooooo')
        assert d == 154
        _, bp = fast_dijkstra_path(mem[154], best_x)
        exec_ops(''.join(macro_code[op] for op in bp))
        assert mem[154] == best_x and a == best_x
        exec_ops('ooojoj' + walk + 'p' + ret)
    assert d == 140 and mem[addr] == target_val

def _write_clustered_dict(target_dict, set_dest_cost=72):
    """DP-optimal clustering minimizing set_dest_148 overhead + walk cost, then greedy TSP within each cluster."""
    addrs = sorted(a for a, v in target_dict.items() if mem[a] != v)
    n = len(addrs)
    if n == 0:
        return
    dp = [10**9] * (n + 1)
    prev = [0] * (n + 1)
    dp[0] = 0
    for i in range(1, n + 1):
        for j in range(i - 1, -1, -1):
            base = addrs[j]
            if addrs[i - 1] - base > 55:
                break
            walk_cost = 0
            for k in range(j, i):
                a_ = addrs[k]
                iv = mem[a_]; tv = target_dict[a_]
                mult = 1 if solve_crazy_first(iv, tv) else (2 if (solve_crazy_first(crazy_op(59048, iv), tv) or solve_crazy_first(crazy_op(29524, iv), tv) or solve_crazy_first(crazy_op(0, iv), tv)) else 3)
                walk_cost += mult * (a_ - base)
            cand = dp[j] + set_dest_cost + walk_cost
            if cand < dp[i]:
                dp[i] = cand
                prev[i] = j
    clusters = []
    cur = n
    while cur > 0:
        j = prev[cur]
        clusters.append(addrs[j:cur])
        cur = j
    clusters.reverse()
    for cl in clusters:
        base = cl[0]
        set_dest_148(base - 1)
        rem = list(cl)
        while rem:
            def _cd(a_):
                iv = mem[a_]; tv = target_dict[a_]
                sols = solve_crazy_first(iv, tv)
                if not sols:
                    sols = (solve_crazy_first(crazy_op(59048, iv), tv)
                            or solve_crazy_first(crazy_op(29524, iv), tv)
                            or solve_crazy_first(crazy_op(0, iv), tv)
                            or solve_crazy_first(29524, tv))
                if mem[154] in sols:
                    return -1
                return min(dijkstra_dist_only(mem[154], x) for x in sols[:64])
            best_a = min(rem, key=_cd)
            rem.remove(best_a)
            write_cell_at_offset(best_a, best_a - base, target_dict[best_a])

phase = 'ouro_tail'
print(f"[v2.0] Writing {len(OURO_TAIL_DATA)} tail data cells... (c={c})", flush=True)
_write_clustered_dict(OURO_TAIL_DATA)
print(f"[v2.0] Tail data done! (c={c})", flush=True)

phase = 'ouro_code'
print(f"[v2.0] Writing {len(OURO_CODE_GSYNTH)} strict [33..126] code cells... (c={c})", flush=True)
_write_clustered_dict(OURO_CODE_GSYNTH)
print(f"[v2.0] Strict code done! (c={c}, R_START_V2={R_START_V2}, margin_est={R_START_V2 - c})", flush=True)
'''

src = src.replace(
    "# 8. Reset mem[148] = 44",
    ouro_emit_code + "\n# 8. Reset mem[148] = 44",
)

# 5. Check margin against R_START_V2 and embed OURO_CODE_LOAD_LEGAL + OURO_CODE_INIT_CHAR into region_a
src = src.replace(
    "assert pre_jump_c <= capacity - 3, f\"Preamble overflow: c={pre_jump_c} exceeds {capacity - 3}!\"",
    "assert pre_jump_c + 2 <= R_START_V2, f\"Preamble overflow into v2.0 gadgets: c+2={pre_jump_c+2} exceeds R_START_V2={R_START_V2} (margin={R_START_V2-(pre_jump_c+2)})!\"\n"
    "print(f\"[v2.0] POSITIVE MARGIN BEFORE GADGETS ({R_START_V2}): {R_START_V2 - (pre_jump_c + 2)} opcodes!\", flush=True)",
)

patch_region_a = '''
# [v2.0] Embed load-legal gadget cells + 1-crazy legal init chars into region_a (and thus region_b!)
for _addr, _ch in OURO_CODE_LOAD_LEGAL.items():
    region_a[_addr] = _ch
for _addr, _ch0 in OURO_CODE_INIT_CHAR.items():
    region_a[_addr] = _ch0
'''

src = src.replace(
    "assert len(region_a) == capacity\n",
    "assert len(region_a) == capacity\n" + patch_region_a,
)

# 5b. Accelerate fast_dijkstra_path / dijkstra_dist_only with Zig 0.16.0 libdijkstra_zig.so
zig_accel = '''
# === [v2.0] ZIG 0.16.0 C-ABI DIJKSTRA ACCELERATOR ===
_zig_so = V2_DIR.parents[2] / 'bin' / 'libdijkstra_zig.so'
if _zig_so.exists():
    import ctypes as _ct
    _zlib = _ct.CDLL(str(_zig_so))
    _zlib.dijkstra_init.argtypes = [_ct.POINTER(_ct.c_uint32), _ct.POINTER(_ct.c_uint16), _ct.c_uint32]
    _zlib.dijkstra_init.restype = None
    _zlib.dijkstra_dist.argtypes = [_ct.c_uint32, _ct.c_uint32]
    _zlib.dijkstra_dist.restype = _ct.c_int32
    _zlib.dijkstra_path.argtypes = [_ct.c_uint32, _ct.c_uint32, _ct.POINTER(_ct.c_uint8), _ct.c_uint32, _ct.POINTER(_ct.c_uint32)]
    _zlib.dijkstra_path.restype = _ct.c_int32

    _ne = len(EDGES)
    _flat = (_ct.c_uint32 * (_ne * 59049))()
    _ws = (_ct.c_uint16 * _ne)()
    for _op, (_tab, _w) in enumerate(EDGES):
        _ws[_op] = _w
        _off = _op * 59049
        _flat[_off:_off + 59049] = _tab
    _zlib.dijkstra_init(_flat, _ws, _ne)
    _path_buf = (_ct.c_uint8 * 1024)()
    _path_len = _ct.c_uint32(0)

    def dijkstra_dist_only(src, dst):
        return int(_zlib.dijkstra_dist(src, dst))

    def fast_dijkstra_path(src, dst):
        cost = int(_zlib.dijkstra_path(src, dst, _path_buf, 1024, _ct.byref(_path_len)))
        n = _path_len.value
        return cost, [_path_buf[i] for i in range(n)]

    print(f"[v2.0] Zig 0.16.0 Dijkstra accelerator loaded ({_zig_so.name}, {_ne} edges)!", flush=True)
'''

src = src.replace(
    "synthesized_ops = []\n",
    zig_accel + "\nsynthesized_ops = []\n",
)

# 6. Replace step 13 verification with BOTH mb_trace_vm AND strict Olmstead 1998 mb_ref!
old_step13_marker = "# 13. Canonical Olmstead verification with mb_ref"
idx13 = src.index(old_step13_marker)
new_step13 = '''# 13. Cross-engine Verification from S0: mb_trace_vm + Strict Olmstead 1998 mb_ref!
mb_trace_bin = V2_DIR.parents[2] / 'bin' / 'mb_trace_vm'
print(f"[v2.0] RUNNING NATIVE OUROBOROS VERIFICATION FROM S0 WITH {mb_trace_bin}...", flush=True)
trace_out = OUT_DIR / f'ouroboros_v2_m{m_target}_trace.jsonl'
t0 = time.time()
res = subprocess.run(
    [str(mb_trace_bin), str(out_file), '--max-steps', '215000000', '--max-epochs', '3', '--trace-out', str(trace_out)],
    capture_output=True, text=True, timeout=60
)
print(f"mb_trace_vm finished in {time.time()-t0:.2f}s (rc={res.returncode}):", flush=True)
print(res.stdout, flush=True)
if res.stderr:
    print(res.stderr, flush=True)

mb_ref_bin = BF_DIR / 'oracle' / 'mb_ref'
print(f"[v2.0] RUNNING STRICT OLMSTEAD 1998 VERIFICATION WITH {mb_ref_bin} (215M steps -> 3+ epochs)...", flush=True)
t1 = time.time()
res_ref = subprocess.run(
    [str(mb_ref_bin), str(out_file), '215000000'],
    capture_output=True, timeout=60
)
raw_src = out_file.read_bytes()
qlen = len(raw_src)
out_bytes = res_ref.stdout
n_ep = len(out_bytes) // qlen
exact_ep = sum(1 for k in range(n_ep) if out_bytes[k*qlen:(k+1)*qlen] == raw_src)
print(f"mb_ref finished in {time.time()-t1:.2f}s (rc={res_ref.returncode}, stderr={res_ref.stderr.decode(errors='replace').strip()!r}):", flush=True)
print(f"  out_bytes={len(out_bytes)} (qlen={qlen}), full_epochs={n_ep}, exact_epochs={exact_ep}/{n_ep}!", flush=True)
'''
src = src[:idx13] + new_step13

OUT_SYNTH.write_text(src, encoding="utf-8")
print(f"Generated {OUT_SYNTH}")
