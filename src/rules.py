"""Terjemahan dua arah antara kontrak GitHub dan mesin keputusan tunggal."""

from .schemas import CompetencySupport, TeamEvaluation
from rsbp_team.model import (
    Dataset,
    Project,
    BACKUP,
    SINGLE,
    SINGLE_UNCERTAIN,
    UNSUPPORTED,
    UNCONFIRMED,
    DEVELOPING,
    ModelError,
    resilience,
    validate_limits,
)

STATUS = {
    BACKUP: "backed_up",
    SINGLE: "single_provider",
    SINGLE_UNCERTAIN: "single_provider_unconfirmed_backup",
    UNSUPPORTED: "unsupported",
    UNCONFIRMED: "unconfirmed",
}


def dataset(snap):
    validate_limits(snap.max_team_size, len(snap.candidates))
    skills = {k.id: k.name for k in snap.required_competencies}
    candidates = {c.code: c.name for c in snap.candidates}
    if len(candidates) != len(snap.candidates) or len(skills) != len(
        snap.required_competencies
    ):
        raise ModelError("Identitas kandidat atau kompetensi berulang")
    p = Project(
        snap.project_id, snap.project_name, tuple(skills), tuple(sorted(candidates))
    )
    return Dataset(
        candidates,
        skills,
        {
            (c.code, s): v
            for c in snap.candidates
            for s, v in c.assessments.items()
            if s in skills
        },
        {p.id: p},
        scenarios={
            snap.scenario_id: frozenset(
                c.code for c in snap.candidates if not c.available
            )
        },
    )


def as_team(ds, ev, w):
    rows = []
    for r in ev.requirements:
        rows.append(
            CompetencySupport(
                r.skill,
                r.name,
                list(r.providers),
                list(r.unknown),
                [
                    c
                    for c in ev.members
                    if c not in ev.unavailable and ds.status(c, r.skill) == DEVELOPING
                ],
                sorted(set(ev.members) & ev.unavailable),
                len(r.providers),
                len(r.unknown),
                STATUS[r.status],
                len(r.providers) == 1,
            )
        )
    return TeamEvaluation(
        ev.members,
        ev.required,
        ev.supported,
        len(ev.unconfirmed),
        len(ev.unsupported),
        len(ev.single_providers),
        float(ev.coverage),
        float(w),
        rows,
        ev.is_full,
    )


def evaluate_team(snap, members):
    team = tuple(dict.fromkeys(members))
    if not 1 <= len(team) <= snap.max_team_size:
        raise ModelError("Ukuran tim di luar batas")
    ds = dataset(snap)
    rs = resilience(ds, snap.project_id, team, snap.scenario_id)
    return as_team(ds, rs.baseline, rs.w)
