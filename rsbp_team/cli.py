"""Antarmuka baris perintah.

Contoh:
  python -m rsbp_team search   --project project:demo --mode compact
  python -m rsbp_team search   --project project:demo --mode resilient --scenario scenario:absent_N
  python -m rsbp_team evaluate --team team:compact --scenario scenario:absent_E
  python -m rsbp_team simulate --team team:resilient --absent E
  python -m rsbp_team simulate --project project:demo --members D E --absent E --max-members 4
Tambahkan --neo4j-uri bolt://localhost:7687 --neo4j-user neo4j --neo4j-password ... untuk data live.
"""

from __future__ import annotations

import argparse
import sys

from .data import DEFAULT_SNAPSHOT, Neo4jRepository, load_snapshot
from .model import ModelError, evaluate, explain, resilience, simulate_absence
from .search import search_teams, total_combinations, verify_result


def _load(args):
    if args.neo4j_uri:
        repo = Neo4jRepository(
            args.neo4j_uri, args.neo4j_user, args.neo4j_password, args.neo4j_database
        )
        try:
            return repo.load()
        finally:
            repo.close()
    return load_snapshot(args.snapshot)


def _resolve(ds, args):
    """Kembalikan (project, members) dari --team atau --project/--members."""
    if args.team:
        if args.team not in ds.teams:
            raise ModelError(f"Tim contoh tidak dikenal: {args.team}")
        t = ds.teams[args.team]
        return t.project, list(t.members)
    if not args.project or not args.members:
        raise ModelError("Berikan --team, atau --project bersama --members")
    return args.project, list(args.members)


def _fmt_team(r) -> str:
    return f"{'+'.join(r.members):<10} ukuran={r.size} C={r.coverage} W={r.w}"


def cmd_search(ds, args) -> None:
    rep = search_teams(
        ds, args.project, args.scenario, args.max_members, args.mode, args.top
    )
    print(
        f"Proyek {args.project} | skenario {args.scenario or 'semua tersedia'} | mode {rep.mode}"
    )
    print(f"Kandidat ({len(rep.pool)}): {' '.join(rep.pool)}")
    print(
        f"Kombinasi diperiksa: {rep.examined} (maks teoretis {total_combinations(len(rep.pool), rep.max_members)}), "
        f"berkecakupan penuh: {rep.full_coverage}, waktu {rep.elapsed_ms:.1f} ms"
    )
    if not rep.results:
        print("Tidak ada tim yang memenuhi seluruh kebutuhan dalam batas anggota ini.")
        return
    for i, r in enumerate(rep.results, 1):
        verify_result(ds, args.project, r, args.scenario)
        print(f"{i:>2}. {_fmt_team(r)}")
    if rep.tied_with_best:
        print(
            f"Catatan: {rep.tied_with_best} tim lain memiliki ukuran dan W yang sama dengan pilihan teratas; "
            "urutan di antara mereka bukan keunggulan substantif."
        )


def cmd_evaluate(ds, args) -> None:
    project, members = _resolve(ds, args)
    from .model import validate_limits

    validate_limits(args.max_members)
    if len(set(members)) > args.max_members:
        raise ModelError("Jumlah anggota melebihi batas")
    ev = evaluate(ds, project, members, args.scenario)
    rs = resilience(ds, project, members, args.scenario)
    print(
        f"Tim {'+'.join(members)} | proyek {project} | skenario {args.scenario or 'semua tersedia'}"
    )
    print(f"C = {ev.supported}/{ev.required} = {float(ev.coverage):.3f} | W = {rs.w}")
    for line in explain(ds, ev):
        print(" -", line)
    for loss in rs.losses:
        lost = ", ".join(r.name for r in loss.lost) or "tidak ada"
        print(f" * tanpa {loss.member}: C={loss.coverage}; kehilangan dukungan: {lost}")


def cmd_simulate(ds, args) -> None:
    project, members = _resolve(ds, args)
    rep = simulate_absence(
        ds, project, members, args.absent, args.scenario, args.max_members
    )
    print(
        f"Tim {'+'.join(members)} tanpa {rep.absent}: C {rep.before.coverage} -> {rep.after.coverage}"
    )
    print("Kehilangan dukungan:", ", ".join(r.name for r in rep.lost) or "tidak ada")
    print(rep.note)
    for r in rep.full_replacements:
        print(
            f"  pengganti penuh   : {r.candidate} (memulihkan {', '.join(r.recovered)})"
        )
    for r in rep.partial_replacements:
        print(
            f"  pengganti parsial : {r.candidate} (memulihkan {', '.join(r.recovered)}; "
            f"tersisa {', '.join(r.remaining)})"
        )


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="rsbp_team",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--snapshot", default=str(DEFAULT_SNAPSHOT))
    p.add_argument("--neo4j-uri"), p.add_argument("--neo4j-user", default="neo4j")
    (
        p.add_argument("--neo4j-password", default="neo4j"),
        p.add_argument("--neo4j-database", default="neo4j"),
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("search", "evaluate", "simulate"):
        s = sub.add_parser(name)
        s.add_argument("--project"), s.add_argument("--scenario")
        s.add_argument("--max-members", type=int, default=4)
        if name == "search":
            s.add_argument(
                "--mode", default="compact", choices=("compact", "resilient")
            )
            s.add_argument("--top", type=int, default=10)
        else:
            s.add_argument("--team"), s.add_argument("--members", nargs="+")
        if name == "simulate":
            s.add_argument("--absent", required=True)
    args = p.parse_args(argv)
    try:
        ds = _load(args)
        if args.cmd == "search" and not args.project:
            raise ModelError("--project wajib untuk search")
        {"search": cmd_search, "evaluate": cmd_evaluate, "simulate": cmd_simulate}[
            args.cmd
        ](ds, args)
    except ModelError as exc:
        print(f"Kesalahan masukan: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
