"""Fast pure-Python alignment primitives used by clustering and annotation.

- ``bounded_levenshtein``: banded global edit distance with early exit once the
  distance is known to exceed a cap (O(n * cap) instead of O(n * m)).
- ``semiglobal_distance``: banded edit distance of a whole query against any
  substring of a (longer) reference around a seed diagonal, i.e. free end gaps
  in the reference. This is what read-vs-reference identity needs: a 300 bp
  amplicon read is a fragment of a 1,500 bp reference, not the whole thing.
- ``KmerIndex``: k-mer -> (reference, position) index that finds candidate
  references and their alignment diagonal by k-mer voting.
"""

from __future__ import annotations

from collections import Counter, defaultdict

K = 8
_MAX_POSTINGS = 64  # skip low-complexity k-mers that occur everywhere


def kmers(seq: str, k: int = K) -> set[str]:
    return {seq[i : i + k] for i in range(len(seq) - k + 1)}


def bounded_levenshtein(a: str, b: str, max_dist: int) -> int | None:
    """Levenshtein distance if it is <= max_dist, else None."""
    n, m = len(a), len(b)
    if abs(n - m) > max_dist:
        return None
    if a == b:
        return 0
    inf = max_dist + 1
    prev = [j if j <= max_dist else inf for j in range(m + 1)]
    for i in range(1, n + 1):
        lo = max(1, i - max_dist)
        hi = min(m, i + max_dist)
        cur = [inf] * (m + 1)
        cur[0] = i if i <= max_dist else inf
        row_min = cur[0]
        ca = a[i - 1]
        for j in range(lo, hi + 1):
            v = prev[j - 1] + (ca != b[j - 1])
            x = prev[j] + 1
            if x < v:
                v = x
            x = cur[j - 1] + 1
            if x < v:
                v = x
            if v > inf:
                v = inf
            cur[j] = v
            if v < row_min:
                row_min = v
        if row_min > max_dist:
            return None
        prev = cur
    return prev[m] if prev[m] <= max_dist else None


def semiglobal_distance(query: str, ref: str, diag: int, band: int) -> int:
    """Edit distance of all of ``query`` vs the best substring of ``ref``.

    Only cells within ``band`` of the diagonal ``ref_pos = query_pos + diag``
    are computed; anything outside counts as unreachable.
    """
    n, m = len(query), len(ref)
    inf = n + m + 1
    width = 2 * band + 1
    # Row 0: free start anywhere in the reference.
    prev = [0 if 0 <= diag - band + k <= m else inf for k in range(width)]
    for i in range(1, n + 1):
        base = i + diag - band
        cur = [inf] * width
        c = query[i - 1]
        for k in range(width):
            j = base + k
            if j < 0 or j > m:
                continue
            best = inf
            if j >= 1:
                best = prev[k] + (c != ref[j - 1])
            if k + 1 < width:
                v = prev[k + 1] + 1
                if v < best:
                    best = v
            if k >= 1:
                v = cur[k - 1] + 1
                if v < best:
                    best = v
            cur[k] = best
        prev = cur
    return min(prev)  # free end in the reference


class KmerIndex:
    def __init__(self, sequences: list[str], k: int = K) -> None:
        self.k = k
        postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for ref_idx, seq in enumerate(sequences):
            for pos in range(len(seq) - k + 1):
                postings[seq[pos : pos + k]].append((ref_idx, pos))
        self.postings = {km: p for km, p in postings.items() if len(p) <= _MAX_POSTINGS}

    def candidates(self, query: str, top: int = 3) -> list[tuple[int, int]]:
        """Best (ref_idx, diagonal) pairs by shared k-mer votes, strongest first."""
        votes: Counter[tuple[int, int]] = Counter()
        k = self.k
        for qpos in range(len(query) - k + 1):
            for ref_idx, rpos in self.postings.get(query[qpos : qpos + k], ()):
                votes[(ref_idx, rpos - qpos)] += 1
        best_per_ref: dict[int, tuple[int, int]] = {}
        for (ref_idx, diag), count in votes.items():
            current = best_per_ref.get(ref_idx)
            if current is None or count > current[0] or (count == current[0] and diag < current[1]):
                best_per_ref[ref_idx] = (count, diag)
        ranked = sorted(best_per_ref.items(), key=lambda item: (-item[1][0], item[0]))
        return [(ref_idx, diag) for ref_idx, (_, diag) in ranked[:top]]
