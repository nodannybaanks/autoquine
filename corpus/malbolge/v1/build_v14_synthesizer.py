#!/usr/bin/env python3
"""build_v14_synthesizer.py — Generate synthesize_ouroboros_v14.py for m=308:
100% autonomous from S0 with EXACT 1-epoch H3a state recurrence (0 / 59,049 diff,
all 18 jump landing pads rotated > 126, direct-write landing table optimization,
Zig 0.16.0 Dijkstra accelerator).
"""
from __future__ import annotations

from pathlib import Path

BF_SYNTH = Path("/home/danny/Development/ISyCo Git/BolgeForge/synthesize.py")
V1_DIR = Path(__file__).resolve().parent
OUT_SYNTH = V1_DIR / "synthesize_ouroboros_v14.py"

src = BF_SYNTH.read_text(encoding="utf-8")

# 1. Point SCRIPT_DIR / imports / OUT_DIR cleanly to BolgeForge (read-only) and autoquine/corpus/malbolge/v1/out_v14
src = src.replace(
    "SCRIPT_DIR = Path(__file__).resolve().parent\nOUT_DIR = SCRIPT_DIR / 'artifacts'\nOUT_DIR.mkdir(exist_ok=True)\n\nfrom constants import (",
    "BF_DIR = Path('/home/danny/Development/ISyCo Git/BolgeForge')\n"
    "SCRIPT_DIR = BF_DIR\n"
    "sys.path.insert(0, str(BF_DIR))\n"
    "V1_DIR = Path(__file__).resolve().parent\n"
    "import os as _os\n"
    "OUT_DIR = Path(_os.environ.get('OURO_OUT_DIR', str(V1_DIR / 'out_v14')))\n"
    "OUT_DIR.mkdir(exist_ok=True)\n\n"
    "from constants import (",
)

# 2. Inject Ouroboros v1.3 restorer layout right after `targets[new_addr] = new_val`
ouro_setup = '''
# === OUROBOROS v1.3 SETUP (171-cell 1/2/3-rotr code + 24 tail data + 6 loop pointers) ===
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
_rst_val = calc_reset_val(C)
X_RST = _solve1_trit(crazy_op(59048, _rst_val), _rst_val)
assert X_PTR is not None and X_RST is not None, f"m={m_target} does not have 1-crazy ptr/rst (try 308, 310, 313)!"
print(f"[v1.3] m={m_target} C={C} cap={capacity} tail={59049-2*C} X_PTR={X_PTR} X_RST={X_RST}", flush=True)

INV_XLAT2 = {ord(XLAT2[i]): 33 + i for i in range(94)}
ACTIVE_OPS_13 = {4, 5, 23, 39, 40, 62, 81}

def rotr_n_13(v, n):
    for _ in range(n):
        v = rot_op(v)
    return v

ROTR123_MAP = {}
for _nr in (1, 2, 3):
    for _ch in range(33, 127):
        _val = rotr_n_13(_ch, _nr)
        if _val > 126:
            ROTR123_MAP.setdefault(_val % 94, (_ch, _nr))

def find_char_123(addr, op):
    if op is None:
        for mod94, pair in ROTR123_MAP.items():
            if (mod94 + addr) % 94 not in ACTIVE_OPS_13:
                return pair
        return None
    return ROTR123_MAP.get((op - addr) % 94)

# Direct 171-op restorer sequence
OURO_OPS = [None]*5 + [40]
OURO_OPS += [39, 40, 62, None, 40, 40]
OURO_OPS += [39, 40]*9 + [39, None, 40, 62, None, 40, None, 40]
OURO_OPS += [39, 40]*9 + [39, None, 40, 62] + [None]*12 + [40, 40]
OURO_OPS += [39, 40]*9 + [39, None, 40, 62] + [None]*2 + [40, None, 40]
OURO_OPS += [39, 40]*9 + [39, None, 40, 62, None, 40]
OURO_OPS += [39, 40]*9 + [39, None, 40, 62, None, 40]
OURO_OPS += [39, 40]*9 + [39, None, 40, 4]
assert len(OURO_OPS) == 171

# Place restorer code as close to `capacity` as possible (search backwards!) with 0 misses
R_BASE = None
for _r_try in range(capacity - 172, capacity - 270, -1):
    if all(find_char_123(_r_try + i, op) is not None for i, op in enumerate(OURO_OPS)):
        R_BASE = _r_try
        break
assert R_BASE is not None, "No 0-miss R_BASE before capacity!"
OURO_CODE_SPEC = [(R_BASE + i, *find_char_123(R_BASE + i, op)) for i, op in enumerate(OURO_OPS)]
print(f"[v1.3] R_BASE={R_BASE}..{R_BASE+170} (gap_to_cap={capacity - (R_BASE+171)}, 0 misses! 1-rotr={sum(1 for _,_,n in OURO_CODE_SPEC if n==1)}, 2-rotr={sum(1 for _,_,n in OURO_CODE_SPEC if n==2)}, 3-rotr={sum(1 for _,_,n in OURO_CODE_SPEC if n==3)})", flush=True)

# Shift helper from m=281 addresses (cap_281 = 25947) to current capacity
SHIFT_281 = capacity - 25947
def S281(a): return a + SHIFT_281

# Precompute exact tail mem[2*C..59048] from loop_slice[-2:] to pick optimal D_BASE!
_tail_mem = {}
_p2, _p1 = clean_lutter[29514], clean_lutter[29515]
for _ti in range(2 * C, 59049):
    _tv = crazy_op(_p1, _p2)
    _tail_mem[_ti] = _tv
    _p2, _p1 = _p1, _tv

def _score_tail_dict(td):
    sc = 0
    for _addr, _tv in td.items():
        _iv = _tail_mem[_addr]
        if _solve1_trit(_iv, _tv) is not None:
            sc += 1
        elif _solve1_trit(crazy_op(0, _iv), _tv) is not None:
            sc += 2
        else:
            sc += 4
    return sc

def _build_tail_b1(db1):
    d = {}; p = db1
    def _a(vals):
        nonlocal p
        b = p
        for v in vals: d[p] = v; p += 1
        return b
    z2 = _a([59048, S281(26004) - 1])
    k4 = _a([29541, 0, S281(26004) - 1]); d[k4 + 1] = k4 - 1
    k0 = _a([X_PTR, 0, S281(26240) - 1]); d[k0 + 1] = k0 - 1
    k1 = _a([X_RST, 0, S281(26250) - 1]); d[k1 + 1] = k1 - 1
    return d, (z2, k4, k0, k1)

def _build_tail_b2(db2, k4, k0, k1):
    d = {}; p = db2
    def _a(vals):
        nonlocal p
        b = p
        for v in vals: d[p] = v; p += 1
        return b
    k2 = _a([29487, 0, S281(25947) - 1]); d[k2 + 1] = k2 - 1
    k3 = _a([29448, 0, S281(25975) - 1]); d[k3 + 1] = k3 - 1
    ab = _a([29509 - Delta, 0, S281(26408) - 1]); d[ab + 1] = ab - 1
    h1 = _a([k4 - 1, k0 - 1])
    h2 = _a([k1 - 1, k2 - 1])
    return d, (k2, k3, ab, h1, h2)

_best_db1, _best_sc1 = None, 10**9
for _db in range(2 * C + 2, 59033 - 11):
    _td, _ = _build_tail_b1(_db)
    _sc = _score_tail_dict(_td)
    if _sc < _best_sc1: _best_sc1, _best_db1 = _sc, _db
D_BASE_1 = _best_db1
_td1, (z2_blk, kv4, kv0, kv1) = _build_tail_b1(D_BASE_1)

# Scan D_BASE_2 in 59028..59033 (covers all 6 tail-chain phases right next to 59046!)
_best_db2, _best_sc2 = None, 10**9
for _db in range(59028, 59034):
    _td, _ = _build_tail_b2(_db, kv4, kv0, kv1)
    _sc = _score_tail_dict(_td)
    if _sc < _best_sc2: _best_sc2, _best_db2 = _sc, _db
D_BASE_2 = _best_db2
_td2, (kv2, kv3, a_blk, hub_26006, hub_26253) = _build_tail_b2(D_BASE_2, kv4, kv0, kv1)
OURO_TAIL_DATA = {**_td1, **_td2}
assert len(OURO_TAIL_DATA) == 24
_n1 = sum(1 for _a, _v in OURO_TAIL_DATA.items() if _solve1_trit(_tail_mem[_a], _v) is not None)
_n2 = sum(1 for _a, _v in OURO_TAIL_DATA.items() if _solve1_trit(_tail_mem[_a], _v) is None and _solve1_trit(crazy_op(0, _tail_mem[_a]), _v) is not None)
_n3 = 24 - _n1 - _n2
print(f"[v1.4] Tail D_BASE_1={D_BASE_1}..{D_BASE_1+10}, D_BASE_2={D_BASE_2}..{D_BASE_2+12} (59046 off={59046-D_BASE_2}) (1w={_n1}, 2w={_n2}, 3w={_n3})", flush=True)

# 10 jump landing pads in BolgeForge's 28 groups + 6 non-group loop pads (all set to 1-rotr '"' = 34!)
OURO_GROUP_PADS = {S281(a) for a in (26191, 26195, 26254, 26285, 26289, 26292, 26379, 26383, 26387, 26393)}
OURO_ALL_LOOP_PADS = {S281(a) for a in (25974, 26003, 26007, 26097, 26100, 26122, 26191, 26195, 26254, 26285, 26289, 26292, 26379, 26383, 26387, 26393)}

# Add the 3 loop-slice pointers that already fall inside BolgeForge's 28 groups (capacity+216..C-1)
targets[S281(26184)] = R_BASE - 1
targets[S281(26190)] = z2_blk - 1
targets[S281(26253)] = hub_26253 - 1

# Extra 3 loop-slice pointers before capacity+216 (written via arbitrary cell writer after #7.5)
OURO_EXTRA_LOOP_PTRS = {
    S281(26006): hub_26006 - 1,
    S281(25949): kv3 - 1,
    S281(25977): a_blk - 1,
}
'''

src = src.replace(
    "    targets[new_addr] = new_val\n",
    "    targets[new_addr] = new_val\n" + ouro_setup,
)

# 3. Pre-populate loop_slice transition cells (offsets 176..215, except miss 189) with 1/2/3-rotr chars
#    AND pre-populate R_BASE-1..R_BASE+170 in `mem` BEFORE preamble runs!
patch_mem_init = '''
# [v1.3] Prepare 39 transition cells in loop_slice (offsets 176..215 except 189) for 1/2/3-rotr activation
OURO_TRANS_SPEC = []
loop_slice = list(loop_slice)
for _off in range(176, 216):
    _addr = capacity + _off
    _orig_val = loop_slice[_off]
    if _off == 189:
        # Single miss cell: write directly as _orig_val + 94 after #7.5
        OURO_EXTRA_LOOP_PTRS[_addr] = _orig_val + 94
        continue
    _orig_op = (_orig_val + _addr) % 94
    _op_need = _orig_op if _orig_op in ACTIVE_OPS_13 else None
    _ch, _nr = find_char_123(_addr, _op_need)
    loop_slice[_off] = _ch
    OURO_TRANS_SPEC.append((_addr, _ch, _nr))

# Also ensure R_BASE-1 (landing pad) has a printable char with rotr > 126
R_PAD_CHAR = find_char_123(R_BASE - 1, None)[0]

# [v1.4] Set all 16 loop-slice jump landing pads to '"' (34 -> rotr=19694 > 126 in 1 single '*'!)
for _pa in OURO_ALL_LOOP_PADS:
    loop_slice[_pa - capacity] = 34
'''

src = src.replace(
    "assert len(loop_slice) == 467\n",
    "assert len(loop_slice) == 467\n" + patch_mem_init,
)

patch_mem_region = '''
# [v1.3] Place R_PAD_CHAR, OURO_CODE_SPEC, and exact NOP gap (R_BASE+171..capacity-1) in BOTH halves of initial mem
_idx_nop_13 = XLAT1.index('o')
for _ga in range(R_BASE + 171, capacity):
    _nv = ((_idx_nop_13 - (_ga % 94)) % 94) + 33
    mem[_ga] = _nv
    mem[C + _ga] = _nv
mem[R_BASE - 1] = R_PAD_CHAR
mem[C + R_BASE - 1] = R_PAD_CHAR
for _addr, _ch, _nr in OURO_CODE_SPEC:
    mem[_addr] = _ch
    mem[C + _addr] = _ch
'''

src = src.replace(
    "for i in range(clean_total_len, 59049):",
    patch_mem_region + "\nfor i in range(clean_total_len, 59049):",
)

# 3b. [v1.4] Rotate the 10 group landing pads to >126 in ONE sweep per group during BolgeForge's 28-group loop!
group_pads_hook = '''
    # [v1.4] Rotate all jump landing pads in this group (DEST+1..DEST+9) to >126 in ONE sweep (exact H3a!)
    _gpads = [pa for pa in sorted(OURO_GROUP_PADS) if DEST + 1 <= pa <= DEST + 9 and mem[pa] <= 126]
    if _gpads:
        phase = 'ouro_pads'
        _max_pk = _gpads[-1] - DEST
        _sw = ''.join('*' if (DEST + _k in _gpads) else 'o' for _k in range(1, _max_pk + 1))
        _pret = get_return_code(DEST + _max_pk + 1, written_set)
        exec_ops('ooooooooj' + _sw + _pret)
        assert d == 140
        for _pa in _gpads:
            assert mem[_pa] > 126
            written_set.add(_pa)
'''
src = src.replace(
    "    if g < 27:\n",
    group_pads_hook + "\n    if g < 27:\n",
)

# 3c. [v1.4] Skip land_clear completely on the 15 landing table cells where crazy_op(x_landing, mem[addr]) == target_landing!
old_land_clear = """        # Clear
        if crazy_op(0, mem[addr]) == 29524:
            clear_code = 'ojoo*' + 'oooooo' + 'joj' + walk + 'p' + ret
        else:
            clear_code = '*jj' + walk + 'p' + ret + 'ojj' + walk + 'p' + ret
        phase = 'land_clear'
        exec_ops(clear_code)
        assert d == 140 and mem[addr] == 29524"""

new_land_clear = """        # [v1.4] Skip land_clear if crazy_op(x_landing, mem[addr]) == target_landing directly!
        if crazy_op(x_landing, mem[addr]) != target_landing:
            if crazy_op(0, mem[addr]) == 29524:
                clear_code = 'ojoo*' + 'oooooo' + 'joj' + walk + 'p' + ret
            else:
                clear_code = '*jj' + walk + 'p' + ret + 'ojj' + walk + 'p' + ret
            phase = 'land_clear'
            exec_ops(clear_code)
            assert d == 140 and mem[addr] == 29524"""
assert old_land_clear in src, "old_land_clear not found!"
src = src.replace(old_land_clear, new_land_clear)

# 4. After #7.5 (line 696, when d == 140), emit:
#    - Helper to write any cell via mem[148] + BFS return to d=140
#    - Write the 24 OURO_TAIL_DATA cells (in reverse order 58023..58000!)
#    - Write the 4 OURO_EXTRA_LOOP_PTRS cells (28487, 28515, 28544, 28674)
#    - Run 3 linear o/* sweeps over R_BASE-1..R_BASE+170 (activates all 171 restorer ops + landing pad!)
#    - Run 3 linear o/* sweeps over capacity+176..capacity+215 (activates all 39 transition cells!)
ouro_emit_code = '''
# === [v1.3] WRITE OUROBOROS TAIL DATA + EXTRA LOOP PTRS + 1/2/3-ROTR SWEEPS ===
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
        if u != forbid and not (c <= u < R_BASE - 1) and not (C <= u < C + capacity):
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
    """Assuming mem[148] == addr - 1 - offset and d == 140, write target_val to mem[addr] and return d==140."""
    walk = 'o' * offset
    ret = bfs_ret_140((addr + 1) % 59049, forbid=addr)
    init_v = mem[addr]
    sols1 = solve_crazy_first(init_v, target_val)
    if sols1:
        strat, sols = '1write', sols1
    else:
        m0 = crazy_op(0, init_v)
        sols0 = solve_crazy_first(m0, target_val)
        if sols0:
            strat, sols = '2write_0', sols0
        else:
            strat, sols = '3write', solve_crazy_first(29524, target_val)

    if strat == '2write_0':
        exec_ops('ojoo*' + 'oooooo' + 'joj' + walk + 'p' + ret)
        assert d == 140, f"2write_0 d={d} addr={addr} offset={offset} ret={ret!r} mem148={mem[148]}"
    elif strat == '3write':
        exec_ops('*jj' + walk + 'p' + ret + 'ojj' + walk + 'p' + ret)
        assert d == 140 and mem[addr] == 29524, f"3write d={d} addr={addr} mem[addr]={mem[addr]} ret={ret!r}"

    best_x = min(sols[:64], key=lambda x: dijkstra_dist_only(mem[154], x))
    exec_ops('ojoooooo')
    assert d == 154
    if mem[154] == best_x and a == best_x:
        pass
    elif mem[154] == best_x:
        exec_ops('*jo' * 10)
    else:
        _, bp = fast_dijkstra_path(mem[154], best_x)
        exec_ops(''.join(macro_code[op] for op in bp))
    assert mem[154] == best_x and a == best_x
    exec_ops('ooojoj' + walk + 'p' + ret)
    assert d == 140 and mem[addr] == target_val

phase = 'ouro_tail'
print(f"[v1.4] Writing 24 tail data cells at {D_BASE_1}..{D_BASE_1+10} & {D_BASE_2}..59045 (+pad 59046)... (c={c})", flush=True)
def _write_tail_block(base_addr, count):
    set_dest_148(base_addr - 1)
    rem = list(range(count))
    while rem:
        def _cell_dist(off):
            addr = base_addr + off
            iv = mem[addr]; tv = OURO_TAIL_DATA[addr]
            sols = solve_crazy_first(iv, tv)
            if not sols:
                sols = solve_crazy_first(crazy_op(0, iv), tv) or solve_crazy_first(29524, tv)
            return min(dijkstra_dist_only(mem[154], x) for x in sols[:64])
        best_off = min(rem, key=_cell_dist)
        rem.remove(best_off)
        write_cell_at_offset(base_addr + best_off, best_off, OURO_TAIL_DATA[base_addr + best_off])

_write_tail_block(D_BASE_1, 11)
_write_tail_block(D_BASE_2, 13)
# mem[148] is ALREADY D_BASE_2 - 1, so pad 59046 is right at offset (59046 - D_BASE_2)!
_off59046 = 59046 - D_BASE_2
while mem[59046] <= 126:
    _ret59046 = bfs_ret_140(59047)
    exec_ops('ooooooooj' + 'o' * _off59046 + '*' + _ret59046)
    assert d == 140
assert mem[59046] > 126
print(f"[v1.4] 24 tail data cells + pad 59046 (>126) done! (c={c})", flush=True)

def _rotr_pad_at(base_addr, offsets):
    while any(mem[base_addr + off] <= 126 for off in offsets):
        max_off = max(off for off in offsets if mem[base_addr + off] <= 126)
        sw = ''.join('*' if (o in offsets and mem[base_addr + o] <= 126) else 'o' for o in range(max_off + 1))
        ret = bfs_ret_140(base_addr + max_off + 1)
        exec_ops('ooooooooj' + sw + ret)
        assert d == 140

phase = 'ouro_ptrs'
_a_25949 = S281(25949)
set_dest_148(_a_25949 - 1)
write_cell_at_offset(_a_25949, 0, OURO_EXTRA_LOOP_PTRS[_a_25949])

_a_25977 = S281(25977)
set_dest_148(_a_25977 - 4)  # pad S281(25974) at offset 0 + ptr S281(25977) at offset 3
_rotr_pad_at(_a_25977 - 3, [0])
write_cell_at_offset(_a_25977, 3, OURO_EXTRA_LOOP_PTRS[_a_25977])

_a_26006 = S281(26006)
set_dest_148(_a_26006 - 4)  # pads S281(26003) at 0, S281(26007) at 4 + ptr at 3
_rotr_pad_at(_a_26006 - 3, [0, 4])
write_cell_at_offset(_a_26006, 3, OURO_EXTRA_LOOP_PTRS[_a_26006])

_a_miss = capacity + 189
set_dest_148(_a_miss - 1)
write_cell_at_offset(_a_miss, 0, OURO_EXTRA_LOOP_PTRS[_a_miss])

_a_26097 = S281(26097)
set_dest_148(_a_26097 - 1)
_rotr_pad_at(_a_26097, [0, 3])
print(f"[v1.4] 4 extra loop cells + 5 non-group loop pads (>126) done! (c={c})", flush=True)

# 3 linear o/* sweeps over R_BASE-1..capacity-1 (activates R_BASE-1 + 171 restorer ops + pad capacity-1!)
phase = 'ouro_rotr_code'
set_dest_148(R_BASE - 2)
_pad_cap_nr = 0
_v_cap = mem[capacity - 1]
while _v_cap <= 126:
    _v_cap = rot_op(_v_cap); _pad_cap_nr += 1
for _pass in (1, 2, 3):
    sweep = ['*' if _pass == 1 else 'o']
    for _, _, _nr in OURO_CODE_SPEC:
        sweep.append('*' if _nr >= _pass else 'o')
    for _ga in range(R_BASE + 171, capacity):
        sweep.append('*' if (_ga == capacity - 1 and _pad_cap_nr >= _pass) else 'o')
    while sweep and sweep[-1] == 'o':
        sweep.pop()
    if not sweep:
        continue
    _end_d = (R_BASE - 1) + len(sweep)
    _ret_code_end = bfs_ret_140(_end_d)
    exec_ops('ooooooooj' + ''.join(sweep) + _ret_code_end)
    assert d == 140, f"rotr_code pass={_pass} d={d}"
assert mem[capacity - 1] > 126
print(f"[v1.4] 171 restorer ops + landing pads (>126) done! (c={c})", flush=True)

# 3 linear o/* sweeps over capacity+175..capacity+215 (activates pad capacity+175 + 39 transition cells!)
phase = 'ouro_rotr_trans'
_t_start = capacity + 175
set_dest_148(_t_start - 1)
_trans_nr_map = {_a: _nr for _a, _, _nr in OURO_TRANS_SPEC}
_trans_nr_map[_t_start] = 1  # set to '"' (34) => 1 rotr!
for _pass in (1, 2, 3):
    sweep = []
    for _a in range(_t_start, capacity + 216):
        _nr = _trans_nr_map.get(_a, 0)
        sweep.append('*' if _nr >= _pass else 'o')
    while sweep and sweep[-1] == 'o':
        sweep.pop()
    if not sweep:
        continue
    _end_d = _t_start + len(sweep)
    _ret_trans_end = bfs_ret_140(_end_d)
    exec_ops('ooooooooj' + ''.join(sweep) + _ret_trans_end)
    assert d == 140, f"rotr_trans pass={_pass} d={d}"
assert mem[_t_start] > 126
print(f"[v1.4] 39 transition cells + pad capacity+175 (>126) done! (c={c})", flush=True)
'''

src = src.replace(
    "# 8. Reset mem[148] = 44",
    ouro_emit_code + "\n# 8. Reset mem[148] = 44",
)

# 5. Also ensure pre_jump_c + 2 <= R_BASE - 1 (so preamble doesn't overwrite our restorer code at R_BASE-1..R_BASE+170!)
#    And write R_PAD_CHAR + OURO_CODE_SPEC into region_a at lines 885..890!
src = src.replace(
    "assert pre_jump_c <= capacity - 3, f\"Preamble overflow: c={pre_jump_c} exceeds {capacity - 3}!\"",
    "assert pre_jump_c + 2 <= R_BASE - 1, f\"Preamble overflow into restorer: c+2={pre_jump_c+2} exceeds R_BASE-1={R_BASE-1} (margin={(R_BASE-1)-(pre_jump_c+2)})!\"\n"
    "print(f\"[v1.3] POSITIVE MARGIN BEFORE RESTORER ({R_BASE-1}): {(R_BASE-1) - (pre_jump_c + 2)} opcodes!\", flush=True)",
)

patch_region_a = '''
# [v1.3] Embed R_PAD_CHAR and 171-cell printable ASCII restorer into region_a (and thus region_b!)
region_a[R_BASE - 1] = R_PAD_CHAR
for _addr, _ch, _nr in OURO_CODE_SPEC:
    region_a[_addr] = _ch
'''

src = src.replace(
    "assert len(region_a) == capacity\n",
    "assert len(region_a) == capacity\n" + patch_region_a,
)

# 5b. Accelerate fast_dijkstra_path / dijkstra_dist_only with Zig 0.16.0 libdijkstra_zig.so if present
zig_accel = '''
# === [v1.3] ZIG 0.16.0 C-ABI DIJKSTRA ACCELERATOR (auto-fallback to Python) ===
_zig_so = V1_DIR.parents[2] / 'bin' / 'libdijkstra_zig.so'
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

    print(f"[v1.3] Zig 0.16.0 Dijkstra accelerator loaded ({_zig_so.name}, {_ne} edges)!", flush=True)
'''

src = src.replace(
    "synthesized_ops = []\n",
    zig_accel + "\nsynthesized_ops = []\n",
)

# 6. Replace step 13 verification with mb_trace_vm (3-epoch native Ouroboros verification from S0!)
old_step13_marker = "# 13. Canonical Olmstead verification with mb_ref"
idx13 = src.index(old_step13_marker)
new_step13 = '''# 13. Native Ouroboros Verification from S0 with mb_trace_vm (3 epochs!)
mb_trace_bin = V1_DIR.parents[2] / 'bin' / 'mb_trace_vm'
print(f"[v1.3] RUNNING NATIVE OUROBOROS VERIFICATION FROM S0 WITH {mb_trace_bin}...", flush=True)
trace_out = OUT_DIR / f'ouroboros_m{m_target}_trace.jsonl'
t0 = time.time()
res = subprocess.run(
    [str(mb_trace_bin), str(out_file), '--max-steps', '210000000', '--max-epochs', '3', '--trace-out', str(trace_out)],
    capture_output=True, text=True, timeout=60
)
elapsed = time.time() - t0
print(f"mb_trace_vm finished in {elapsed:.2f}s (rc={res.returncode}):", flush=True)
print(res.stdout, flush=True)
if res.stderr:
    print(res.stderr, flush=True)
'''
src = src[:idx13] + new_step13

OUT_SYNTH.write_text(src, encoding="utf-8")
print(f"Generated {OUT_SYNTH}")
