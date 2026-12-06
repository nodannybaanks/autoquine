#!/usr/bin/env python3
"""build_v13_synthesizer.py — Generate and run synthesize_ouroboros_v13.py for m=308
using BolgeForge/synthesize.py as read-only template, without modifying BolgeForge.
"""
from __future__ import annotations

from pathlib import Path

BF_SYNTH = Path("/home/danny/Development/ISyCo Git/BolgeForge/synthesize.py")
V1_DIR = Path(__file__).resolve().parent
OUT_SYNTH = V1_DIR / "synthesize_ouroboros_v13.py"

src = BF_SYNTH.read_text(encoding="utf-8")

# 1. Point SCRIPT_DIR / imports / OUT_DIR cleanly to BolgeForge (read-only) and autoquine/corpus/malbolge/v1/out_v13
src = src.replace(
    "SCRIPT_DIR = Path(__file__).resolve().parent\nOUT_DIR = SCRIPT_DIR / 'artifacts'\nOUT_DIR.mkdir(exist_ok=True)\n\nfrom constants import (",
    "BF_DIR = Path('/home/danny/Development/ISyCo Git/BolgeForge')\n"
    "SCRIPT_DIR = BF_DIR\n"
    "sys.path.insert(0, str(BF_DIR))\n"
    "V1_DIR = Path(__file__).resolve().parent\n"
    "OUT_DIR = V1_DIR / 'out_v13'\n"
    "OUT_DIR.mkdir(exist_ok=True)\n\n"
    "from constants import (",
)

# 2. Inject Ouroboros v1.3 restorer layout right after `targets[new_addr] = new_val`
ouro_setup = '''
# === OUROBOROS v1.3 SETUP (171-cell 1/2/3-rotr code + 24 tail data + 6 loop pointers) ===
assert m_target == 308, "v1.3 restorer layout calibrated for m=308 (1-crazy for both ptr & rst!)"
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

# Place restorer code right before `capacity` (in free region_a space!) with 0 misses
R_BASE = None
for _r_try in range(capacity - 270, capacity - 172):
    if all(find_char_123(_r_try + i, op) is not None for i, op in enumerate(OURO_OPS)):
        R_BASE = _r_try
        break
assert R_BASE is not None, "No 0-miss R_BASE before capacity!"
OURO_CODE_SPEC = [(R_BASE + i, *find_char_123(R_BASE + i, op)) for i, op in enumerate(OURO_OPS)]
print(f"[v1.3] R_BASE={R_BASE}..{R_BASE+170} (0 misses! 1-rotr={sum(1 for _,_,n in OURO_CODE_SPEC if n==1)}, 2-rotr={sum(1 for _,_,n in OURO_CODE_SPEC if n==2)}, 3-rotr={sum(1 for _,_,n in OURO_CODE_SPEC if n==3)})", flush=True)

# Shift helper from m=281 addresses (cap_281 = 25947) to current m=308 (capacity = 28485, shift = +2538)
SHIFT_281 = capacity - 25947
def S281(a): return a + SHIFT_281

# Tail data block (24 cells at D_BASE = 58000..58023, well inside 57904..59048)
D_BASE = 58000
OURO_TAIL_DATA = {}
_dp = D_BASE
def _alloc(vals):
    global _dp
    b = _dp
    for v in vals:
        OURO_TAIL_DATA[_dp] = v
        _dp += 1
    return b

# Deterministic 1-crazy constants for m=308:
#   ptr (S281(26240)=28778): 58464 -> 29230? Wait: m=308 C=28952 -> 2C-4=57900 -> C-4=28948 => X = 58221!
#   rst (S281(26250)=28788): 16780? -> reset_val(28952) => X = 30586!
#   ph_25947: 111 -> 37 => 29487
#   ph_25975: 37 -> INV_XLAT2[117]=103 => 29448
#   ph_26004: 70 -> crazy(59048,70) -> crazy(29541,.) == 74
z2_blk    = _alloc([59048, S281(26004) - 1])
kv4       = _alloc([29541, 0, S281(26004) - 1]); OURO_TAIL_DATA[kv4 + 1] = kv4 - 1
kv0       = _alloc([58221, 0, S281(26240) - 1]); OURO_TAIL_DATA[kv0 + 1] = kv0 - 1
kv1       = _alloc([30586, 0, S281(26250) - 1]); OURO_TAIL_DATA[kv1 + 1] = kv1 - 1
kv2       = _alloc([29487, 0, S281(25947) - 1]); OURO_TAIL_DATA[kv2 + 1] = kv2 - 1
kv3       = _alloc([29448, 0, S281(25975) - 1]); OURO_TAIL_DATA[kv3 + 1] = kv3 - 1
a_blk     = _alloc([29509 - Delta, 0, S281(26408) - 1]); OURO_TAIL_DATA[a_blk + 1] = a_blk - 1
hub_26006 = _alloc([kv4 - 1, kv0 - 1])
hub_26253 = _alloc([kv1 - 1, kv2 - 1])
assert len(OURO_TAIL_DATA) == 24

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
'''

src = src.replace(
    "assert len(loop_slice) == 467\n",
    "assert len(loop_slice) == 467\n" + patch_mem_init,
)

patch_mem_region = '''
# [v1.3] Place R_PAD_CHAR and OURO_CODE_SPEC in BOTH half1 and half2 of initial mem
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

# 4. After #7.5 (line 696, when d == 140), emit:
#    - Helper to write any cell via mem[148] + BFS return to d=140
#    - Write the 24 OURO_TAIL_DATA cells (in reverse order 58023..58000!)
#    - Write the 4 OURO_EXTRA_LOOP_PTRS cells (28487, 28515, 28544, 28674)
#    - Run 3 linear o/* sweeps over R_BASE-1..R_BASE+170 (activates all 171 restorer ops + landing pad!)
#    - Run 3 linear o/* sweeps over capacity+176..capacity+215 (activates all 39 transition cells!)
ouro_emit_code = '''
# === [v1.3] WRITE OUROBOROS TAIL DATA + EXTRA LOOP PTRS + 1/2/3-ROTR SWEEPS ===
def bfs_ret_140(start_d, max_depth=14):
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
    ret = bfs_ret_140((addr + 1) % 59049)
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
        assert d == 140
    elif strat == '3write':
        exec_ops('*jj' + walk + 'p' + ret + 'ojj' + walk + 'p' + ret)
        assert d == 140 and mem[addr] == 29524

    best_x = min(sols[:8], key=lambda x: dijkstra_dist_only(mem[154], x))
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
print(f"[v1.3] Writing 24 tail data cells at {D_BASE}..{D_BASE+23}... (c={c})", flush=True)
set_dest_148(D_BASE - 1)
for _k in range(23, -1, -1):
    write_cell_at_offset(D_BASE + _k, _k, OURO_TAIL_DATA[D_BASE + _k])
print(f"[v1.3] 24 tail data cells written! (c={c})", flush=True)

phase = 'ouro_ptrs'
for _addr, _val in sorted(OURO_EXTRA_LOOP_PTRS.items()):
    set_dest_148(_addr - 1)
    write_cell_at_offset(_addr, 0, _val)
print(f"[v1.3] 4 extra loop cells written! (c={c})", flush=True)

# 3 linear o/* sweeps over R_BASE-1..R_BASE+170 (activates landing pad + all 171 restorer ops!)
phase = 'ouro_rotr_code'
set_dest_148(R_BASE - 2)
_ret_code_end = bfs_ret_140(R_BASE + 171)
for _pass in (1, 2, 3):
    sweep = ['*' if _pass == 1 else 'o']  # R_BASE - 1 landing pad needs 1 rotr
    for _, _, _nr in OURO_CODE_SPEC:
        sweep.append('*' if _nr >= _pass else 'o')
    exec_ops('ooojoj' + ''.join(sweep) + _ret_code_end)
    assert d == 140
print(f"[v1.3] 171 restorer ops + landing pad activated (>126)! (c={c})", flush=True)

# 3 linear o/* sweeps over capacity+176..capacity+215 (activates 39 transition cells!)
phase = 'ouro_rotr_trans'
_t_start = capacity + 176
set_dest_148(_t_start - 1)
_ret_trans_end = bfs_ret_140(capacity + 216)
_trans_nr_map = {_a: _nr for _a, _, _nr in OURO_TRANS_SPEC}
for _pass in (1, 2, 3):
    sweep = []
    for _a in range(_t_start, capacity + 216):
        _nr = _trans_nr_map.get(_a, 0)
        sweep.append('*' if _nr >= _pass else 'o')
    exec_ops('ooojoj' + ''.join(sweep) + _ret_trans_end)
    assert d == 140
print(f"[v1.3] 39 transition cells activated (>126)! (c={c})", flush=True)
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
