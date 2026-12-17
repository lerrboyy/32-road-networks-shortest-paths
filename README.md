# 32 Road Networks: Fastest Python Shortest Paths

[![make.fun competition](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![make.fun rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/lerrboyy/32-road-networks-shortest-paths/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![make.fun reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/lerrboyy/32-road-networks-shortest-paths/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

Entry for the make.fun bounty "32 Road Networks: Fastest Python
Shortest Paths": for each of up to 32 weighted directed maps, find the
shortest distances from the dispatch hubs and report how many nodes
are reachable and the sum of their distances — in pure Python 3.13
(standard library only), as fast as possible.

## How it works

`main.py` reads the single test file from `/input/<id>.in` and writes
one `<reachable> <distance-sum>` line per map to `/output/<id>.out`.
With no `/input` directory it reads stdin and writes stdout, so the
public sample can be piped through it.

1. **C-speed parsing.** Every integer in the file is parsed in one
   pass by the `_json` C scanner: spaces and newlines are translated
   to commas, turning the input into a JSON array of integers.
   Importing `_json` and `_heapq` directly also skips compiling
   `json.py`/`heapq.py` on the grader's read-only filesystem.
2. **Adjacency from strided slices.** Roads are stored as
   `(weight, node)` tuples in per-node lists, built by one
   comprehension over strided slices of the flat integer list.
3. **One multi-source Dijkstra per map**, all hubs seeded at distance
   0, each node counted and summed as it settles; stale heap entries
   are skipped by distance comparison, and the search stops early
   once every node has settled.
4. **Shape-based special cases.** Very dense maps (at least twice as
   many roads as node pairs, so parallel roads dominate) first
   collapse to the cheapest road per ordered pair. Small-weight maps
   (maximum road length at most 16, detected by a cheap sampled check
   and verified exactly) use Dial's circular bucket queue instead of
   a binary heap — queued distances always fit in a window of
   `max_weight + 1` buckets, however large distances grow.
5. **No gc.** The program allocates only short-lived acyclic data, so
   cyclic garbage collection is disabled.

Everything is deterministic — no randomness anywhere — so repeated
runs write identical bytes. Distances and sums are exact Python
integers, well past 2^32.

## Verification

All three public examples from the bounty kit (brief sample, edge
cases, 20-map practice test) reproduce the reference output byte for
byte. The solver was also checked against an independent plain-array
Dijkstra oracle (no heap) on hundreds of generated maps covering
chains with shortcuts, dense parallel roads and self-loops,
zero-length and small-weight roads, long roads with distance sums
past 10^12, grids, disconnected maps, single-node/no-road/all-hub
edges, and a largest-size map (5,000 nodes, 25,000 roads, 10 hubs).

## License

MIT — see `LICENSE`.
