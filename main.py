"""32 Road Networks: fastest Python shortest paths.

Reads one test (T weighted directed maps, each with S dispatch hubs)
from the single file in /input and writes, per map, the number of
reachable nodes and the sum of their shortest distances from the
nearest hub to the matching file in /output.

Speed notes (least CPU wins, stdlib only, Python 3.13 -P -s):
- All integers are parsed in one C pass: spaces/newlines are translated
  to commas and the _json C scanner reads the result as a JSON array.
  Importing _json directly skips compiling json.py, just as importing
  _heapq skips heapq.py (the grader filesystem is read-only, so every
  Python module import is compiled again on every run).
- Roads become adjacency lists of (weight, node) tuples built with
  strided slices of the flat integer list, so building is a single
  comprehension over C-made slices.
- The search is one multi-source Dijkstra per map (all hubs seeded at
  distance 0), counting and summing each node as it settles.
- Two shape-based special cases: very dense maps (many parallel roads
  between few nodes) collapse parallels to the cheapest road per pair
  before searching, and small-weight maps (max road length <= 16, found
  by a cheap sampled check then verified exactly) use Dial's circular
  bucket queue instead of a binary heap.
- gc is disabled: the program allocates only short-lived acyclic data
  and exits, so cyclic collection can only cost time.

Everything is deterministic: no randomness, ties resolve the same way
on every run, and repeated runs write identical bytes.
"""

import gc
import os
import sys
from _heapq import heappop, heappush
from _json import make_scanner

gc.disable()

INF = 1 << 62
DIAL_MAX_WEIGHT = 16
# Bytes 32 (space) and 10 (LF) become 44 (comma) for the JSON scanner.
_TO_COMMAS = bytes.maketrans(b" \n", b",,")


class _ScannerContext:
    """Attribute bag the _json C scanner reads its hooks from."""

    object_hook = None
    object_pairs_hook = None
    parse_int = int
    parse_float = float
    parse_constant = float
    strict = True
    memo = {}


_scan = make_scanner(_ScannerContext())


def parse_ints(data):
    """Parse every plain decimal integer in data into a list, in C.

    The input holds only digits, single spaces and LFs, so translating
    the separators to commas and wrapping in brackets yields a JSON
    array of integers. A trailing 0 absorbs the final comma; the extra
    value sits past every map and is never read.
    """
    text = "[" + data.translate(_TO_COMMAS).decode() + "0]"
    return _scan(text, 0)[0]


def solve_map(nums, i, out):
    """Solve one map starting at nums[i]; append its answer line.

    Returns the index just past this map's roads.
    """
    n = nums[i]
    m = nums[i + 1]
    s = nums[i + 2]
    i += 3
    hubs = nums[i:i + s]
    i += s
    end = i + 3 * m
    sources = nums[i:end:3]
    targets = nums[i + 1:end:3]
    weights = nums[i + 2:end:3]

    # Dial's buckets pay off only for small weights. A strided sample
    # rejects large-weight maps for almost nothing; the exact max is
    # computed only when the sample looks small.
    dial_weight = -1
    if m:
        step = m // 64 or 1
        if max(weights[::step]) <= DIAL_MAX_WEIGHT:
            wmax = max(weights)
            if wmax <= DIAL_MAX_WEIGHT:
                dial_weight = wmax

    if m >= 2 * n * n:
        # Dense map: parallel roads dominate. Keep only the cheapest
        # road per ordered pair (self-loops can never shorten a path
        # with non-negative weights, so they are dropped too).
        best = [dict() for _ in range(n)]
        for u, v, w in zip(sources, targets, weights):
            if u != v:
                row = best[u]
                if w < row.get(v, INF):
                    row[v] = w
        adj = [[(w, v) for v, w in row.items()] for row in best]
    else:
        adj = [[] for _ in range(n)]
        [adj[u].append((w, v)) for u, v, w in zip(sources, targets, weights)]

    dist = [INF] * n
    count = 0
    total = 0

    if dial_weight >= 0:
        # Circular Dial queue: queued distances always lie within
        # [cur, cur + dial_weight], so dial_weight + 1 buckets suffice
        # and advancing to the next non-empty bucket scans at most
        # dial_weight slots however large the distances grow.
        width = dial_weight + 1
        buckets = [[] for _ in range(width)]
        queued = 0
        for h in hubs:
            dist[h] = 0
            buckets[0].append(h)
            queued += 1
        cur = 0
        idx = 0
        while queued:
            bucket = buckets[idx]
            while bucket:
                u = bucket.pop()
                queued -= 1
                if dist[u] != cur:
                    continue
                count += 1
                total += cur
                if count == n:
                    queued = 0
                    break
                for w, v in adj[u]:
                    nd = cur + w
                    if nd < dist[v]:
                        dist[v] = nd
                        j = idx + w
                        if j >= width:
                            j -= width
                        buckets[j].append(v)
                        queued += 1
            if not queued:
                break
            for delta in range(1, width):
                j = idx + delta
                if j >= width:
                    j -= width
                if buckets[j]:
                    cur += delta
                    idx = j
                    break
    else:
        heap = []
        for h in hubs:
            dist[h] = 0
            heap.append((0, h))
        push = heappush
        pop = heappop
        while heap:
            d, u = pop(heap)
            if d != dist[u]:
                continue
            count += 1
            total += d
            if count == n:
                break
            for w, v in adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd, v))

    out.append("%d %d" % (count, total))
    return end


def solve(data):
    nums = parse_ints(data)
    out = []
    i = 1
    for _ in range(nums[0]):
        i = solve_map(nums, i, out)
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
    except OSError:
        names = []
    if not names:
        # Local sample check: piped stdin in, stdout out.
        sys.stdout.write(solve(sys.stdin.buffer.read()))
        return
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        answer = solve(fh.read())
    out_name = name[:-3] + ".out"
    # Clear the output directory's contents only, never the directory
    # itself (it is a grader mount point).
    try:
        for stale in os.listdir(out_dir):
            if stale != out_name:
                os.remove(os.path.join(out_dir, stale))
    except OSError:
        pass
    with open(os.path.join(out_dir, out_name), "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
