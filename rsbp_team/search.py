"""Pencarian komposisi tim eksak pada skala terbatas (<= 15 kandidat, <= 4 anggota).

Semua kombinasi tidak kosong sampai batas anggota diperiksa (maksimum 1.940), lalu
diurutkan menurut dua cara baca yang dinyatakan terbuka (tanpa bobot arbitrer):

  compact   : anggota paling sedikit di antara tim berkecakupan penuh, lalu W tertinggi
  resilient : W tertinggi di antara tim berkecakupan penuh, lalu anggota paling sedikit

Jalur cepat memakai bitmask; hasil akhir diverifikasi ulang oleh model.evaluate().
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from math import comb

from .model import (
    OWNED,
    Dataset,
    Evaluation,
    ModelError,
    Resilience,
    evaluate,
    resilience,
    unavailable_for,
    validate_limits,
    validate_project,
)

MODES = ("compact", "resilient")


@dataclass(frozen=True)
class TeamResult:
    members: tuple[str, ...]
    coverage: Fraction
    w: Fraction

    @property
    def size(self) -> int:
        return len(self.members)

    @property
    def is_full(self) -> bool:
        return self.coverage == 1


@dataclass(frozen=True)
class SearchReport:
    project: str
    mode: str
    pool: tuple[str, ...]
    max_members: int
    examined: int  # seluruh kombinasi tidak kosong yang diperiksa
    full_coverage: int  # jumlah tim berkecakupan penuh
    results: tuple[TeamResult, ...]
    tied_with_best: int  # tim lain dengan (ukuran, W) sama dengan pilihan terbaik
    elapsed_ms: float

    @property
    def best(self) -> TeamResult | None:
        return self.results[0] if self.results else None


def total_combinations(n: int, k: int) -> int:
    return sum(comb(n, i) for i in range(1, min(k, n) + 1))


def candidate_pool(ds: Dataset, project_id: str, scenario=None) -> tuple[str, ...]:
    """Kandidat yang memenuhi syarat proyek dan tersedia pada skenario."""
    project = validate_project(ds, project_id)
    unavailable = unavailable_for(ds, scenario)
    return tuple(c for c in project.eligible if c not in unavailable)


def _masks(
    ds: Dataset, requires: tuple[str, ...], pool: tuple[str, ...]
) -> dict[str, int]:
    masks = {}
    for c in pool:
        m = 0
        for i, skill in enumerate(requires):
            if ds.status(c, skill) == OWNED:
                m |= 1 << i
        masks[c] = m
    return masks


def search_teams(
    ds: Dataset,
    project_id: str,
    scenario=None,
    max_members: int = 4,
    mode: str = "compact",
    top_n: int = 10,
    pool: tuple[str, ...] | None = None,
    require_full: bool = True,
) -> SearchReport:
    if mode not in MODES:
        raise ModelError(f"Mode tidak dikenal: {mode}. Pilihan: {', '.join(MODES)}")
    validate_limits(max_members)
    project = validate_project(ds, project_id)
    available = candidate_pool(ds, project_id, scenario)
    pool = tuple(sorted(pool)) if pool is not None else available
    if set(pool) - set(available):
        raise ModelError(
            "Ada kandidat tidak dikenal, absen, atau tidak memenuhi syarat"
        )
    if type(top_n) is not int or top_n < 1:
        raise ModelError("Jumlah hasil harus positif")
    if len(set(pool)) != len(pool):
        raise ModelError("Daftar kandidat memuat duplikat")
    validate_limits(max_members, len(pool))
    t0 = time.perf_counter()
    n = len(project.requires)
    full_mask = (1 << n) - 1
    masks = _masks(ds, project.requires, pool)

    def count(mask: int) -> int:
        return bin(mask).count("1")

    rows: list[TeamResult] = []
    examined = full_cover = 0
    for k in range(1, min(max_members, len(pool)) + 1):
        for team in combinations(pool, k):
            examined += 1
            covered = 0
            for c in team:
                covered |= masks[c]
            is_full = covered == full_mask
            full_cover += is_full
            if require_full and not is_full:
                continue
            if k == 1:
                w = Fraction(0)
            else:
                w = min(Fraction(count(_union(masks, team, skip=m)), n) for m in team)
            rows.append(TeamResult(team, Fraction(count(covered), n), w))

    if mode == "compact":
        key = lambda r: (r.size, -r.w, r.members)
        tie = lambda r: (r.size, r.w)
    else:
        key = lambda r: (-r.w, r.size, r.members)
        tie = lambda r: (r.w, r.size)
    rows.sort(key=key)
    tied = 0
    if rows:
        best_tie = tie(rows[0])
        tied = sum(1 for r in rows[1:] if tie(r) == best_tie)
    return SearchReport(
        project_id,
        mode,
        pool,
        max_members,
        examined,
        full_cover,
        tuple(rows[:top_n]),
        tied,
        (time.perf_counter() - t0) * 1000,
    )


def _union(masks: dict[str, int], team: tuple[str, ...], skip: str) -> int:
    out = 0
    for c in team:
        if c != skip:
            out |= masks[c]
    return out


def verify_result(
    ds: Dataset, project_id: str, result: TeamResult, scenario=None
) -> tuple[Evaluation, Resilience]:
    """Hitung ulang hasil jalur cepat dengan model referensi; selisih berarti ada bug."""
    ev = evaluate(ds, project_id, result.members, scenario)
    rs = resilience(ds, project_id, result.members, scenario)
    if ev.coverage != result.coverage or rs.w != result.w:
        raise AssertionError(
            f"Selisih jalur cepat vs model untuk {result.members}: "
            f"{result.coverage}/{result.w} vs {ev.coverage}/{rs.w}"
        )
    return ev, rs
