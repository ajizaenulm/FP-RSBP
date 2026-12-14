"""Ukur waktu pencarian pada beberapa ukuran kumpulan kandidat (proposal 4.6).

    python scripts/benchmark.py [--repeat 30] [--out docs/benchmark.md]
Melaporkan median dan sebaran (min, maks, simpangan baku) per ukuran kumpulan.
"""

from __future__ import annotations

import argparse, platform, statistics, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rsbp_team import load_snapshot, search_teams
from rsbp_team.search import candidate_pool, total_combinations


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=30)
    ap.add_argument("--out")
    args = ap.parse_args()
    ds = load_snapshot()
    rows = [
        "| Kandidat | Kombinasi | Median (ms) | Min (ms) | Maks (ms) | Simpangan baku (ms) |",
        "|---|---|---|---|---|---|",
    ]
    for project in ("project:demo", "project:automation"):
        full = candidate_pool(ds, project)
        rows.append(f"| **{project}** | | | | | |")
        for n in (5, 8, 10, 12, 15):
            pool = full[:n]
            times = []
            for _ in range(args.repeat):
                t0 = time.perf_counter()
                for mode in ("compact", "resilient"):
                    search_teams(ds, project, max_members=4, mode=mode, pool=pool)
                times.append((time.perf_counter() - t0) * 1000 / 2)
            rows.append(
                f"| {n} | {total_combinations(n, 4)} | {statistics.median(times):.2f} | "
                f"{min(times):.2f} | {max(times):.2f} | {statistics.pstdev(times):.2f} |"
            )
    env = f"Mesin: Python {platform.python_version()}, {platform.system()} {platform.machine()}, ulangan {args.repeat}x per ukuran (rata-rata dua mode)."
    out = "\n".join(rows) + "\n\n" + env + "\n"
    print(out)
    if args.out:
        Path(args.out).write_text(
            "# Hasil pengukuran waktu pencarian\n\n" + out, encoding="utf8"
        )


if __name__ == "__main__":
    main()
