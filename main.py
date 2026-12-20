import os
import sys
sys.setrecursionlimit(10000)


_GEOMETRY = {}


def geometry(n):
    # Peers and lines depend only on N; a batch reuses them per puzzle.
    got = _GEOMETRY.get(n)
    if got is None:
        peers = []
        for r in range(n):
            for c in range(n):
                p = [r * n + cc for cc in range(n) if cc != c]
                p += [rr * n + c for rr in range(n) if rr != r]
                peers.append(p)
        lines = [[r * n + c for c in range(n)] for r in range(n)]
        lines += [[r * n + c for r in range(n)] for c in range(n)]
        got = (peers, lines)
        _GEOMETRY[n] = got
    return got


def solve_one(n, grid, ineq):
    nn = n * n
    full = (1 << (n + 1)) - 2  # bits 1..n
    dom = [full] * nn
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << v
    peers, lines = geometry(n)
    greater = [[] for _ in range(nn)]  # cells that must be > i
    smaller = [[] for _ in range(nn)]  # cells that must be < i
    for a, b in ineq:
        greater[a].append(b)
        smaller[b].append(a)
    # Chain bounds: longest inequality chain ending / starting at each cell.
    # The graph is a DAG (values strictly increase along it).
    lo = [1] * nn
    hi = [n] * nn
    order = []
    state = [0] * nn

    def visit(i):
        state[i] = 1
        for j in greater[i]:
            if not state[j]:
                visit(j)
        order.append(i)

    for i in range(nn):
        if not state[i]:
            visit(i)
    for i in reversed(order):  # smaller cells first
        for j in greater[i]:
            if lo[j] < lo[i] + 1:
                lo[j] = lo[i] + 1
    for i in order:  # greater cells first
        for j in smaller[i]:
            if hi[j] > hi[i] - 1:
                hi[j] = hi[i] - 1
    for i in range(nn):
        m = dom[i] & (((1 << (hi[i] + 1)) - 2) ^ ((1 << lo[i]) - 2))
        if not m:
            return None
        dom[i] = m

    def propagate(dom, queue):
        inq = [False] * nn
        for i in queue:
            inq[i] = True
        head = 0
        while True:
            while head < len(queue):
                i = queue[head]
                head += 1
                inq[i] = False
                m = dom[i]
                if not m:
                    return False
                if m & (m - 1) == 0:  # singleton: clear from peers
                    for p in peers[i]:
                        if dom[p] & m:
                            dom[p] &= ~m
                            if not dom[p]:
                                return False
                            if not inq[p]:
                                inq[p] = True
                                queue.append(p)
                mn = (m & -m).bit_length() - 1
                mx = m.bit_length() - 1
                # i < j  =>  j > mn ;  k < i  =>  k < mx
                clear_low = (1 << (mn + 1)) - 1
                for j in greater[i]:
                    if dom[j] & clear_low:
                        dom[j] &= ~clear_low
                        if not dom[j]:
                            return False
                        if not inq[j]:
                            inq[j] = True
                            queue.append(j)
                keep_below = (1 << mx) - 2
                for k in smaller[i]:
                    if dom[k] & ~keep_below:
                        dom[k] &= keep_below
                        if not dom[k]:
                            return False
                        if not inq[k]:
                            inq[k] = True
                            queue.append(k)
            # Hidden singles in every row and column.
            changed = False
            for line in lines:
                once = 0
                twice = 0
                for i in line:
                    m = dom[i]
                    twice |= once & m
                    once |= m
                if once != full:
                    return False
                singles = once & ~twice
                if singles:
                    for i in line:
                        hit = dom[i] & singles
                        if hit and dom[i] != hit:
                            if hit & (hit - 1):
                                return False
                            dom[i] = hit
                            changed = True
                            if not inq[i]:
                                inq[i] = True
                                queue.append(i)
            if not changed:
                return True

    def search(dom):
        # Pick the open cell with the fewest candidates (MRV).
        best = -1
        best_bits = 99
        for i in range(nn):
            m = dom[i]
            if m & (m - 1):
                bits = m.bit_count()
                if bits < best_bits:
                    best_bits = bits
                    best = i
                    if bits == 2:
                        break
        if best < 0:
            return dom
        m = dom[best]
        while m:
            bit = m & -m
            m ^= bit
            nd = dom[:]
            nd[best] = bit
            if propagate(nd, [best]):
                got = search(nd)
                if got is not None:
                    return got
        return None

    if not propagate(dom, list(range(nn))):
        return None
    solved = search(dom)
    if solved is None:
        return None
    return [m.bit_length() - 1 for m in solved]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = os.listdir(in_dir)
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    out_lines = []
    for _ in range(t):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        grid = nums[pos:pos + n * n]
        pos += n * n
        ineq = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineq.append((r1 * n + c1, r2 * n + c2))
        sol = solve_one(n, grid, ineq)
        for r in range(n):
            out_lines.append(" ".join(map(str, sol[r * n:(r + 1) * n])))
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, out_name), "w") as f:
        f.write("\n".join(out_lines) + "\n")


if __name__ == "__main__":
    main()
