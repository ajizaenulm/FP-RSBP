"""Adapter untuk kontrak ProjectSnapshot pada repositori awal."""

from .schemas import CandidateProfile, CompetencyRef, ProjectSnapshot
from rsbp_team.model import validate_limits, unavailable_for, validate_project


def snapshot(ds, pid, scenario="scenario:baseline", limit=4):
    p = validate_project(ds, pid)
    validate_limits(limit, len(p.eligible))
    absent = unavailable_for(ds, scenario)
    if not isinstance(scenario, str):
        scenario = (
            "scenario:baseline"
            if not absent
            else "scenario:absent_" + "_".join(sorted(absent))
        )
    return ProjectSnapshot(
        pid,
        p.name,
        scenario,
        ds.scenario_names.get(scenario, scenario),
        [CompetencyRef(s, ds.short(s)) for s in p.requires],
        [
            CandidateProfile(
                "candidate:" + c,
                c,
                ds.candidates[c],
                c not in absent,
                {s: ds.status(c, s) for s in p.requires},
            )
            for c in p.eligible
        ],
        limit,
    )


def read_live(uri, user, password, database):
    """Satu transaksi baca untuk semua mode dan tab."""
    from rsbp_team.data import Neo4jRepository

    repo = Neo4jRepository(uri, user, password, database)
    try:
        return repo.load()
    finally:
        repo.close()
