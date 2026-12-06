const std = @import("std");

const N: usize = 59049;
const MAX_EDGES: usize = 32;
const HEAP_CAP: usize = 524288;

// Transposed adjacency table: all outgoing neighbors of node u fit in 1 cache line!
var adj: [N][MAX_EDGES]u16 = undefined;
var edge_w: [MAX_EDGES]u16 = undefined;
var n_edges: usize = 0;

var dist_arr: [N]u16 = undefined;
var seen_gen: [N]u32 = [_]u32{0} ** N;
var parent_node: [N]u16 = undefined;
var parent_op: [N]u8 = undefined;
var cur_gen: u32 = 0;

var heap_buf: [HEAP_CAP]u32 = undefined;

inline fn nextGen() u32 {
    cur_gen +%= 1;
    if (cur_gen == 0) {
        @memset(&seen_gen, 0);
        cur_gen = 1;
    }
    return cur_gen;
}

inline fn heapPush(len: *usize, val: u32) void {
    var i = len.*;
    len.* = i + 1;
    while (i > 0) {
        const p = (i - 1) >> 1;
        const pv = heap_buf[p];
        if (pv <= val) break;
        heap_buf[i] = pv;
        i = p;
    }
    heap_buf[i] = val;
}

inline fn heapPop(len: *usize) u32 {
    const res = heap_buf[0];
    const new_len = len.* - 1;
    len.* = new_len;
    if (new_len == 0) return res;
    const last = heap_buf[new_len];
    var i: usize = 0;
    while (true) {
        const l = (i << 1) + 1;
        if (l >= new_len) break;
        const r = l + 1;
        var smallest = l;
        if (r < new_len and heap_buf[r] < heap_buf[l]) {
            smallest = r;
        }
        const sv = heap_buf[smallest];
        if (last <= sv) break;
        heap_buf[i] = sv;
        i = smallest;
    }
    heap_buf[i] = last;
    return res;
}

pub export fn dijkstra_init(
    flat_tables: [*]const u32,
    weights: [*]const u16,
    num_edges: u32,
) callconv(.c) void {
    const ne: usize = @min(@as(usize, num_edges), MAX_EDGES);
    n_edges = ne;
    for (0..ne) |op| {
        edge_w[op] = weights[op];
        const base = op * N;
        for (0..N) |u| {
            adj[u][op] = @intCast(flat_tables[base + u]);
        }
    }
}

pub export fn dijkstra_dist(src: u32, dst: u32) callconv(.c) i32 {
    if (src == dst) return 0;
    const g = nextGen();
    const s: usize = @intCast(src);
    const t: usize = @intCast(dst);

    seen_gen[s] = g;
    dist_arr[s] = 0;

    var hlen: usize = 0;
    heapPush(&hlen, src);

    const ne = n_edges;
    while (hlen > 0) {
        const packed_val = heapPop(&hlen);
        const cost: u16 = @intCast(packed_val >> 16);
        const u: usize = @intCast(packed_val & 0xFFFF);
        if (u == t) return @intCast(cost);
        if (cost > dist_arr[u]) continue;

        const row = &adj[u];
        for (0..ne) |op| {
            const v: usize = row[op];
            const nd: u16 = cost + edge_w[op];
            if (seen_gen[v] != g or nd < dist_arr[v]) {
                seen_gen[v] = g;
                dist_arr[v] = nd;
                heapPush(&hlen, (@as(u32, nd) << 16) | @as(u32, @intCast(v)));
            }
        }
    }
    return 999999;
}

pub export fn dijkstra_path(
    src: u32,
    dst: u32,
    out_ops: [*]u8,
    max_len: u32,
    out_len: *u32,
) callconv(.c) i32 {
    if (src == dst) {
        out_len.* = 0;
        return 0;
    }
    const g = nextGen();
    const s: usize = @intCast(src);
    const t: usize = @intCast(dst);

    seen_gen[s] = g;
    dist_arr[s] = 0;

    var hlen: usize = 0;
    heapPush(&hlen, src);

    const ne = n_edges;
    while (hlen > 0) {
        const packed_val = heapPop(&hlen);
        const cost: u16 = @intCast(packed_val >> 16);
        const u: usize = @intCast(packed_val & 0xFFFF);
        if (u == t) {
            // Reconstruct path backwards into temporary stack buffer, then reverse into out_ops
            var rev: [1024]u8 = undefined;
            var k: usize = 0;
            var curr: usize = t;
            while (curr != s) {
                rev[k] = parent_op[curr];
                curr = parent_node[curr];
                k += 1;
            }
            const write_n = @min(k, @as(usize, max_len));
            for (0..write_n) |i| {
                out_ops[i] = rev[k - 1 - i];
            }
            out_len.* = @intCast(write_n);
            return @intCast(cost);
        }
        if (cost > dist_arr[u]) continue;

        const row = &adj[u];
        for (0..ne) |op| {
            const v: usize = row[op];
            const nd: u16 = cost + edge_w[op];
            if (seen_gen[v] != g or nd < dist_arr[v]) {
                seen_gen[v] = g;
                dist_arr[v] = nd;
                parent_node[v] = @intCast(u);
                parent_op[v] = @intCast(op);
                heapPush(&hlen, (@as(u32, nd) << 16) | @as(u32, @intCast(v)));
            }
        }
    }
    out_len.* = 0;
    return 0;
}
