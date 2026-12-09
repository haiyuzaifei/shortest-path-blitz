"""Shortest Path Blitz solver.

Reads one case from /input/<id>.in, writes answers to /output/<id>.out.
(On the process driver the mounts arrive as MAKEFUN_INPUT_DIR /
MAKEFUN_OUTPUT_DIR instead; for local testing: `python3 main.py <in> <out>`,
or stdin/stdout.)

Dijkstra once per distinct query source, stopping as soon as every target
of that source is settled. Exact Python ints throughout (distances can
exceed 2**53); zero weights and parallel edges handled by plain Dijkstra.
"""

import os
import sys
from heapq import heappop, heappush

INF = 1 << 62


def solve(nums):
    n = nums[0]
    m = nums[1]
    q = nums[2]

    adj = [[] for _ in range(n)]
    idx = 3
    maxw = 0
    for _ in range(m):
        u = nums[idx]
        v = nums[idx + 1]
        w = nums[idx + 2]
        idx += 3
        if w > maxw:
            maxw = w
        adj[u].append((v, w))

    # Group queries by source; dedupe targets per source.
    # by_src: source -> {target: [query indices]}
    by_src = {}
    for qi in range(q):
        s = nums[idx]
        t = nums[idx + 1]
        idx += 2
        d = by_src.get(s)
        if d is None:
            by_src[s] = {t: [qi]}
        else:
            lst = d.get(t)
            if lst is None:
                d[t] = [qi]
            else:
                lst.append(qi)

    ans = [-1] * q
    if m == 0:
        # No edges: only s == t is reachable, at distance 0.
        for s, d in by_src.items():
            lst = d.get(s)
            if lst is not None:
                for qi in lst:
                    ans[qi] = 0
        return ans

    dist = [INF] * n
    touched = []  # nodes whose dist was set this round, to reset cheaply

    if maxw == 0:
        # Every reachable node is at distance 0: plain stack search.
        for s, d in by_src.items():
            targets = d
            remaining = len(targets)
            if s in targets:
                for qi in targets[s]:
                    ans[qi] = 0
                remaining -= 1
            if remaining == 0:
                continue
            stack = [s]
            seen = bytearray(n)
            seen[s] = 1
            while stack and remaining:
                u = stack.pop()
                for v, _w in adj[u]:
                    if not seen[v]:
                        seen[v] = 1
                        lst = targets.get(v)
                        if lst is not None:
                            for qi in lst:
                                ans[qi] = 0
                            remaining -= 1
                            if remaining == 0:
                                break
                        stack.append(v)
        return ans

    # General case: Dijkstra per source, early stop.
    for s, targets in by_src.items():
        remaining = len(targets)
        lst0 = targets.get(s)
        if lst0 is not None:
            for qi in lst0:
                ans[qi] = 0
            remaining -= 1
            del targets[s]  # do not count s again when it is popped
        if remaining == 0:
            continue
        if not adj[s]:
            continue
        if maxw <= 8:
            _dial(s, targets, remaining, adj, dist, touched, ans, maxw + 1)
            continue
        heap = [(0, s)]
        dist[s] = 0
        touched.append(s)
        push = heappush
        pop = heappop
        dl = dist
        tg = targets.get
        while heap:
            du, u = pop(heap)
            if du != dl[u]:
                continue
            lst = tg(u)
            if lst is not None:
                for qi in lst:
                    ans[qi] = du
                remaining -= 1
                if remaining == 0:
                    break
            au = adj[u]
            for v, w in au:
                nd = du + w
                if nd < dl[v]:
                    if dl[v] == INF:
                        touched.append(v)
                    dl[v] = nd
                    push(heap, (nd, v))
        for v in touched:
            dist[v] = INF
        touched.clear()

    return ans


def _dial(s, targets, remaining, adj, dist, touched, ans, nb):
    """Dial's bucket Dijkstra for small integer weights (max edge weight
    nb - 1). Queued distances always span at most nb - 1, so nb circular
    buckets suffice; a bucket's live entries all share one distance."""
    buckets = [[] for _ in range(nb)]
    buckets[0].append(s)
    dist[s] = 0
    touched.append(s)
    dl = dist
    tg = targets.get
    cur = 0
    bi = 0
    while remaining:
        b = buckets[bi]
        if not b:
            found = False
            for k in range(1, nb):
                j = bi + k
                if j >= nb:
                    j -= nb
                if buckets[j]:
                    cur += k
                    bi = j
                    b = buckets[j]
                    found = True
                    break
            if not found:
                break
        v = b.pop()
        if dl[v] != cur:
            continue  # stale bucket entry, superseded by a shorter path
        lst = tg(v)
        if lst is not None:
            for qi in lst:
                ans[qi] = cur
            remaining -= 1
            if remaining == 0:
                break
        for to, w in adj[v]:
            nd = cur + w
            if nd < dl[to]:
                if dl[to] == INF:
                    touched.append(to)
                dl[to] = nd
                buckets[nd % nb].append(to)
    for v in touched:
        dist[v] = INF
    touched.clear()


def main(argv):
    in_path = None
    out_path = None
    if len(argv) >= 3:
        in_path, out_path = argv[1], argv[2]
    else:
        in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        try:
            names = os.listdir(in_dir)
        except OSError:
            names = []
        for name in names:
            if name.endswith(".in"):
                in_path = os.path.join(in_dir, name)
                out_path = os.path.join(out_dir, name[:-3] + ".out")
                break
        else:
            if names:
                name = names[0]
                in_path = os.path.join(in_dir, name)
                out_path = os.path.join(out_dir, name + ".out")
    if in_path is None:
        data = sys.stdin.buffer.read()
    else:
        with open(in_path, "rb") as f:
            data = f.read()
    nums = list(map(int, data.split()))
    ans = solve(nums)
    out = "\n".join(map(str, ans))
    if out_path is None:
        sys.stdout.write(out + "\n")
    else:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w") as f:
            f.write(out + "\n")


if __name__ == "__main__":
    main(sys.argv)
