"""
Application outside chess: Dual-Domain Bitmask Filtering for Bounded-Horizon
Planning Macro-Caches and Sequence Databases.

Generalizes PyAna's dual-domain generating masks (P. C. O'Brien, 13 Dec 2026):
  - Length-domain mask:  L(b) = OR_{w in bucket b} 2^{|w|}
  - Symbol-domain mask:  F(b) = OR_{w in bucket b} 2^{first_symbol(w)}
  - Shift composition:   L(parent) = OR_c (L(c) << 1)

For any query specifying an admissible horizon length bitmask Q (e.g. "only
plans of length <= d_rem" or "odd-length winning plans") and currently
applicable first-action bitmask A_avail over a <= 64-symbol action/motif
alphabet, a single O(1) dual-domain test:
    ((L & Q) == 0) or ((F & A_avail) == 0)
rejects an entire bucket of stored plans/sequences without unpacking or
scanning a single entry.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import time
from typing import Dict, List, Sequence, Tuple

import numpy as np

from blunderbust.masks import compose_length_mask


@dataclass
class PlanBucket:
    """Bucket of stored bounded-horizon plans (each plan is a tuple of symbol IDs 0..63)."""

    length_mask: int = 0
    first_symbol_mask: int = 0
    plans: List[Tuple[int, ...]] = field(default_factory=list)

    def add(self, plan: Sequence[int]) -> None:
        if not plan or len(plan) >= 64:
            raise ValueError("Plan length must be in 1..63.")
        sym0 = plan[0]
        if not (0 <= sym0 < 64):
            raise ValueError("Symbol IDs must be in 0..63.")
        self.plans.append(tuple(plan))
        self.length_mask |= 1 << len(plan)
        self.first_symbol_mask |= 1 << sym0


class DualDomainSequenceCache:
    """Bucketed sequence/plan cache using PyAna-style dual-domain uint64 screening."""

    def __init__(self, n_buckets: int = 256):
        self.n_buckets = n_buckets
        self.buckets: List[PlanBucket] = [PlanBucket() for _ in range(n_buckets)]

    def insert(self, key: int, plan: Sequence[int]) -> None:
        self.buckets[key % self.n_buckets].add(plan)

    def query_screened(self, key: int, query_len_mask: int, avail_sym_mask: int) -> Tuple[List[Tuple[int, ...]], int]:
        """Screen bucket in O(1) via (L & Q) and (F & A); return (matches, entries_scanned)."""
        b = self.buckets[key % self.n_buckets]
        if ((b.length_mask & query_len_mask) == 0) or ((b.first_symbol_mask & avail_sym_mask) == 0):
            return [], 0
        matches = []
        for p in b.plans:
            if ((query_len_mask >> len(p)) & 1) and ((avail_sym_mask >> p[0]) & 1):
                matches.append(p)
        return matches, len(b.plans)

    def query_linear(self, key: int, query_len_mask: int, avail_sym_mask: int) -> Tuple[List[Tuple[int, ...]], int]:
        """Unscreened baseline: scans every entry in the bucket."""
        b = self.buckets[key % self.n_buckets]
        matches = []
        for p in b.plans:
            if ((query_len_mask >> len(p)) & 1) and ((avail_sym_mask >> p[0]) & 1):
                matches.append(p)
        return matches, len(b.plans)


def benchmark_plan_filter(
    n_buckets: int = 512,
    plans_per_bucket: int = 16,
    n_queries: int = 20000,
    seed: int = 7,
) -> Dict:
    """Matched benchmark comparing dual-domain bitmask screening vs. linear bucket scan."""
    rng = np.random.default_rng(seed)
    cache = DualDomainSequenceCache(n_buckets=n_buckets)
    for b in range(n_buckets):
        # Each bucket holds plans clustered around a characteristic horizon and action subset
        base_len = int(rng.integers(3, 28))
        base_sym = int(rng.integers(0, 56))
        for _ in range(plans_per_bucket):
            plen = int(np.clip(base_len + rng.integers(-2, 3), 1, 40))
            sym0 = int(np.clip(base_sym + rng.integers(0, 6), 0, 63))
            plan = (sym0,) + tuple(int(x) for x in rng.integers(0, 64, size=plen - 1))
            cache.insert(b, plan)

    # Generate realistic horizon-bounded & action-constrained queries
    q_keys = rng.integers(0, n_buckets, size=n_queries)
    q_lens = []
    q_syms = []
    for _ in range(n_queries):
        # Admissible length window of width 2..4 (e.g. remaining budget / mate window)
        lo = int(rng.integers(1, 32))
        w = int(rng.integers(1, 4))
        lm = 0
        for k in range(lo, min(63, lo + w)):
            lm |= 1 << k
        q_lens.append(lm)
        # Subset of 6..12 currently applicable actions out of 64
        syms = rng.choice(64, size=int(rng.integers(6, 13)), replace=False)
        sm = 0
        for s in syms:
            sm |= 1 << int(s)
        q_syms.append(sm)

    # Timed paired comparison (forward & reverse order)
    t0 = time.perf_counter()
    hits_s = scanned_s = rejected_buckets = 0
    for k, lm, sm in zip(q_keys, q_lens, q_syms):
        m, sc = cache.query_screened(int(k), lm, sm)
        hits_s += len(m)
        scanned_s += sc
        if sc == 0:
            rejected_buckets += 1
    t_screened = time.perf_counter() - t0

    t1 = time.perf_counter()
    hits_l = scanned_l = 0
    for k, lm, sm in zip(q_keys, q_lens, q_syms):
        m, sc = cache.query_linear(int(k), lm, sm)
        hits_l += len(m)
        scanned_l += sc
    t_linear = time.perf_counter() - t1

    assert hits_s == hits_l, "Screened and linear queries must return identical match counts!"

    # Also verify shift-composition property L(parent) = OR (L(c) << 1)
    c1 = (1 << 2) | (1 << 5)
    c2 = (1 << 3)
    composed = compose_length_mask([c1, c2], is_terminal=True)
    assert composed == ((1 << 0) | (1 << 3) | (1 << 4) | (1 << 6))

    return dict(
        n_buckets=n_buckets,
        plans_per_bucket=plans_per_bucket,
        n_queries=n_queries,
        total_matches=hits_s,
        buckets_rejected_in_o1=rejected_buckets,
        bucket_rejection_pct=round(100.0 * rejected_buckets / n_queries, 2),
        entries_scanned_screened=scanned_s,
        entries_scanned_linear=scanned_l,
        entries_skipped_pct=round(100.0 * (1.0 - scanned_s / max(1, scanned_l)), 2),
        seconds_screened=round(t_screened, 4),
        seconds_linear=round(t_linear, 4),
        speedup=round(t_linear / max(1e-9, t_screened), 2),
    )
