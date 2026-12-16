"""Offline consistency and finite boundary checks. No network, Lean or models."""

import json
import re
import sys
from fractions import Fraction
from functools import cache
from hashlib import sha256
from itertools import combinations, permutations, product
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verify_files():
    data = json.loads((HERE / "manifest.json").read_text())
    tasks = data["tasks"]
    assert len(tasks) == len({t["id"] for t in tasks}) == 10
    assert len({t["baseline_file"] for t in tasks}) == 10
    assert len({t["target"] for t in tasks}) == 10
    root = HERE.parents[2]
    protocol = json.loads((root / "protocols/open-8h-v6/protocol.json").read_text())
    for t in tasks:
        folder = root / "research/candidates" / t["id"]
        meta = json.loads((folder / "candidate.json").read_text())
        for key in ("id", "title", "title_zh", "target"):
            assert meta[key] == t[key], (key, t["id"])
        assert meta["typecheck"] == "passed"
        receipt = meta["typecheck_details"]
        env = protocol["environment"]
        assert receipt["mathlib_revision"] == env["mathlib_revision"]
        assert env["lean_toolchain"] == "leanprover/lean4:v" + receipt["lean"]
        assert receipt["exit_code"] == 0
        assert receipt["positive_type"] == receipt["negated_type"] == "Prop"
        assert set(receipt["definition_axioms"]) <= {
            "propext",
            "Classical.choice",
            "Quot.sound",
        }
        assert receipt["statement_sha256"] == t["statement_sha256"]
        assert (
            json.loads((root / meta["environment"]).read_text())["environment"]
            == protocol["environment"]
        )
        card = HERE / t["baseline_file"]
        for file, key in [
            (folder / "PROBLEM.md", "problem"),
            (folder / "Statement.lean", "statement"),
            (card, "baseline"),
        ]:
            assert sha256(file.read_bytes()).hexdigest() == t[key + "_sha256"], file
        assert t["target"] in card.read_text()
        sources = re.findall(r"\]\((https://[^)]+)\)", card.read_text())
        assert len(sources) >= 2 and list(dict.fromkeys(sources)) == t["sources"]
        assert "](" + card.name + ")" in (HERE / "README.md").read_text()
    for file in HERE.glob("*.md"):
        for ref in re.findall(r"\]\(([^)]+)\)", file.read_text()):
            if not ref.startswith("https://"):
                assert (HERE / ref).is_file(), (file, ref)
    print(
        "10 cards, candidate files, receipts, environment fields and local links match"
    )


def sat():
    def decode(bits):
        result, clause, i = [], [], 0
        while i < len(bits):
            if bits[i] == 0:
                assert len(clause) == 3
                result.append(tuple(clause))
                clause = []
                i += 1
                continue
            j = bits.index(0, i)
            clause.append((j - i - 1, bits[j + 1]))
            i = j + 2
        assert not clause
        return tuple(result)

    def satisfiable(f):
        return any(
            all(any(v[i] == b for i, b in c) for c in f)
            for v in product(range(2), repeat=2)
        )

    clauses = list(product(product(range(2), repeat=2), repeat=3))
    seen = set()
    for m in range(3):
        for f in product(clauses, repeat=m):
            x = tuple(
                bit
                for c in f
                for bit in [z for i, b in c for z in [1] * (i + 1) + [0, b]] + [0]
            )
            assert len(x) == 10 * m + sum(i for c in f for i, _ in c)
            assert decode(x) == f and x not in seen
            seen.add(x)
            # The two signs for each variable define complementary assignment masks.
            masks = ((5, 10), (3, 12))
            mask = 15
            for (i, b), (j, c), (k, d) in f:
                mask &= masks[i][b] | masks[j][c] | masks[k][d]
            assert bool(mask) == satisfiable(f)
    assert len(seen) == 4161
    print("01 SAT:", len(seen), "encodings")


def clique():
    def accepts(n, edges):
        return any(
            all(e in edges for e in combinations(s, 2))
            for s in combinations(range(n), n // 2)
        )

    count = 0
    for n in range(4, 11):
        for e in combinations(range(n), 2):
            s = sorted(e + tuple(i for i in range(n) if i not in e)[: n // 2 - 2])
            edges = set(combinations(s, 2))
            assert accepts(n, edges) and not accepts(n, edges - {e})
            count += 1
    for m in (4, 6):
        E = list(combinations(range(m), 2))
        for mask in range(1 << len(E)):
            edges = {e for i, e in enumerate(E) if mask >> i & 1}
            assert accepts(m, edges) == accepts(m + 1, edges)
    print("02 Half-clique:", count, "sensitive edges and padding 4->5, 6->7")


def query_depth(universe, yes, cuts):
    # At each node discard infeasible inputs, then optimize the worst remaining branch.
    @cache
    def depth(u):
        if not (u & yes) or not (u & ~yes):
            return 0
        return 1 + min(
            max(depth(u & s), depth(u & ~s)) for s in cuts if u & s and u & ~s
        )

    return depth(universe)


def graphs():
    totals = []
    for n in range(2, 5):
        E = list(combinations(range(n), 2))
        m = len(E)
        ps = [
            [E.index(tuple(sorted((p[i], p[j])))) for i, j in E]
            for p in permutations(range(n))
        ]

        def canonical(x, ps=ps, m=m):
            return min(sum(1 << p[i] for i in range(m) if x >> i & 1) for p in ps)

        reps = [canonical(x) for x in range(1 << m)]
        classes = sorted(set(reps))
        indices = [classes.index(x) for x in reps]
        U = (1 << (1 << m)) - 1
        splits = [sum(1 << x for x in range(1 << m) if x >> i & 1) for i in range(m)]
        pairs = {
            (indices[x], indices[x | (1 << i)]) for x in range(1 << m) for i in range(m)
        }
        count = 0
        for p in range(1, (1 << len(classes)) - 1):
            if any((p >> i & 1) > (p >> j & 1) for i, j in pairs):
                continue
            yes = sum(1 << x for x, i in enumerate(indices) if p >> i & 1)
            assert query_depth(U, yes, splits) == m
            count += 1
        assert count >= m
        totals.append(count)
    assert totals == [1, 3, 22]
    print("03 Evasiveness: nontrivial properties for n=2..4", totals)


def minor_rank(A):
    # For these tiny matrices, an independent cofactor expansion is inexpensive.
    def det(B):
        if not B:
            return 1
        return sum(
            (-1) ** j * a * det([row[:j] + row[j + 1 :] for row in B[1:]])
            for j, a in enumerate(B[0])
        )

    rows, cols = range(len(A)), range(len(A[0]))
    for d in range(min(len(rows), len(cols)), 0, -1):
        for I, J in product(combinations(rows, d), combinations(cols, d)):
            if det([[A[i][j] for j in J] for i in I]):
                return d
    return 0


def log_rank():
    def rank(A):
        rows = [list(map(Fraction, row)) for row in A]
        basis = {}
        for v in rows:
            for i in range(len(v)):
                a = v[i]
                if a:
                    if i not in basis:
                        basis[i] = [x / a for x in v]
                        break
                    v = [x - a * y for x, y in zip(v, basis[i])]
        return len(basis)

    count = 0
    for m, n in product(range(1, 4), repeat=2):
        U = (1 << (m * n)) - 1
        cuts = [
            sum(
                1 << (i * n + j)
                for i in range(m)
                for j in range(n)
                if (i, j)[axis] == k
            )
            for axis, d in enumerate([m, n])
            for k in range(d)
        ]
        # At size <= 3, every nontrivial binary split isolates one index.
        for x in range(U + 1):
            A = [[(x >> (i * n + j)) & 1 for j in range(n)] for i in range(m)]
            r = rank(A)
            assert r == minor_rank(A)
            d = query_depth(U, x, cuts)
            assert r <= 2**d and d <= r + 1
            if m == n == 2 and x == 1:
                assert (r, d) == (1, 2)
            count += 1
    print("04 Log-rank:", count, "matrices")


def directed():
    count = 0
    for n in range(1, 6):
        edges = list(combinations(range(n), 2))
        for choices in product(range(3), repeat=len(edges)):
            arcs = {e if z == 1 else e[::-1] for e, z in zip(edges, choices) if z}
            if all(n <= 3 * sum(i == u for i, _ in arcs) for u in range(n)):
                assert any(
                    (i, j) in arcs and (j, k) in arcs and (k, i) in arcs
                    for i, j, k in permutations(range(n), 3)
                )
            count += 1
    for n in range(1, 1001):
        assert (2000 * ((n + 2) // 3) >= 677 * n) == (
            (n % 3 == 1 and n <= 127) or (n % 3 == 2 and n <= 62)
        )
    print("05 Directed triangles:", count, "oriented graphs and rounding up to 1000")


def tetrahedron():
    def free(n, h):
        return all(
            any(t not in h for t in combinations(s, 3))
            for s in combinations(range(n), 4)
        )

    for n in (4, 5):
        ts = list(combinations(range(n), 3))
        for mask in range(1 << len(ts)):
            h = {t for i, t in enumerate(ts) if mask >> i & 1}
            if free(n, h):
                assert 4 * len(h) <= 3 * len(ts)
    for m in range(2, 7):

        def allowed(t):
            c = [i % 3 for i in t]
            return len(set(c)) == 3 or any(
                c.count(i) == 2 and (i + 1) % 3 in c for i in c
            )

        h = {t for t in combinations(range(3 * m), 3) if allowed(t)}
        assert len(h) == m**3 + 3 * m * comb(m, 2) and free(3 * m, h)
    bound = Fraction(14993367693127837, 26880000000000000)
    assert Fraction(5, 9) < bound < Fraction(557789, 1000000)
    print(
        "06 Tetrahedron: n=4,5 and balanced examples; exact gap", bound - Fraction(5, 9)
    )


def cycle():
    code = [
        (0, 0),
        (0, 2),
        (1, 4),
        (2, 0),
        (2, 2),
        (3, 4),
        (4, 1),
        (4, 6),
        (5, 3),
        (6, 5),
    ]
    assert len(set(code)) == 10
    for x, y in combinations(code, 2):
        assert any(2 <= (i - j) % 7 <= 5 for i, j in zip(x, y))
    assert 134753 * 10**60 > 3258020**10
    # Only the published integer in entry 9a is checked, not the independent set.
    M = int(
        "139378758015561263343430978784160506660984950664728880891128"
        "798382461123746741220493586589580727684852846508266160015506"
        "566068867195027192926002502344185119563586198336622524641639"
        "230415848701409203820088312308535393031735257778893819298894"
        "464061729190004450073808972285429007137616552542549514003464"
        "611899890933010129113981717356132301962469175249701081633857"
    )
    q = 3258840747759329015143042308943
    assert q**700 < M * 10**21000 < (q + 1) ** 700
    print("07 C7: 45 separated pairs and rate arithmetic at k=10,700")


def fourier():
    count = 0
    for n in range(1, 4):
        N = 1 << n
        for f in product((-1, 1), repeat=N):
            weights = [
                Fraction(
                    sum(y * (-1) ** ((s & x).bit_count()) for x, y in enumerate(f)), N
                )
                ** 2
                for s in range(N)
            ]
            spectral = sum(s.bit_count() * w for s, w in enumerate(weights))
            flips = sum(f[x] != f[x ^ (1 << j)] for x in range(N) for j in range(n))
            assert sum(weights) == 1 and spectral == Fraction(flips, N)
            if f == (-1, -1, -1, 1):
                assert spectral == 1 and weights == [Fraction(1, 4)] * 4
            count += 1
    print("08 FEI:", count, "Boolean truth tables")


def tuza():
    @cache
    def pack(ts):
        return max((1 + pack(tuple(t for t in ts if not t & a)) for a in ts), default=0)

    @cache
    def cover(ts):
        if not ts:
            return 0
        return 1 + min(
            cover(tuple(t for t in ts if not t & (1 << i)))
            for i in range(ts[0].bit_length())
            if ts[0] & (1 << i)
        )

    count = 0
    sharp = []
    for n in range(3, 7):
        edges = list(combinations(range(n), 2))
        triangles = [
            sum(1 << edges.index(e) for e in combinations(v, 2))
            for v in combinations(range(n), 3)
        ]
        matches = 0
        for x in range(1 << len(edges)):
            ts = tuple(t for t in triangles if x & t == t)
            nu, tau = pack(ts), cover(ts)
            assert nu <= tau <= 2 * nu
            matches += tau == 2 * nu > 0
            count += 1
        sharp.append(matches)
    assert count == 33864 and sharp == [0, 1, 26, 726]
    print("09 Tuza:", count, "graphs, positive equalities", sharp)


def runners():
    def distance(x):
        return min(x % 1, (-x) % 1)

    def check(vs):
        k = len(vs)
        target = Fraction(1, k + 1)
        times = {
            (z + sign * target) / abs(v)
            for v in vs
            for z in range(abs(v) + 1)
            for sign in (-1, 1)
        }
        return any(
            0 <= t <= 1 and all(distance(t * v) >= target for v in vs) for t in times
        )

    for k in range(1, 9):
        for vs in combinations(range(1, 9), k):
            assert check(vs)
        assert min(distance(Fraction(i, k + 1)) for i in range(1, k + 1)) == Fraction(
            1, k + 1
        )
    assert check((-2, 2, 4, -6, 4))
    print("10 Lonely runner: 255 positive speed sets plus signed repeats")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O so checks cannot be disabled.")
    verify_files()
    for check in [
        sat,
        clique,
        graphs,
        log_rank,
        directed,
        tetrahedron,
        cycle,
        fourier,
        tuza,
        runners,
    ]:
        check()
