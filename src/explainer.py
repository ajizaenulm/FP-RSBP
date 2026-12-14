"""Jejak keputusan per kompetensi, termasuk sumber dan status yang belum dinilai."""

from dataclasses import asdict
from .schemas import ExplanationReport
from .rules import evaluate_team

CONDITIONS = {
    "backed_up": "H ≥ 2",
    "single_provider": "H = 1 dan U = 0",
    "single_provider_unconfirmed_backup": "H = 1 dan U > 0",
    "unsupported": "H = 0 dan U = 0",
    "unconfirmed": "H = 0 dan U > 0",
}


def evidence(snap, members):
    t = evaluate_team(snap, members)
    items = []
    for r in t.supports:
        items.append(
            dict(
                **asdict(r),
                rule=CONDITIONS[r.status],
                project=snap.project_id,
                assessments=[
                    dict(
                        candidate=c.code,
                        available=c.available,
                        assessed=r.competency_id in c.assessments
                        and c.assessments[r.competency_id] != "unknown",
                        status=c.assessments.get(r.competency_id, "unknown"),
                        synthetic=c.synthetic,
                    )
                    for c in snap.candidates
                    if c.code in t.members
                ],
            )
        )
    return ExplanationReport(
        snap.scenario_id,
        list(t.members),
        f"Tim {', '.join(t.members)} memenuhi {t.supported_count}/{t.required_count} kebutuhan {snap.project_name}.",
        items,
        [
            f"{t.unconfirmed_count} kebutuhan belum terkonfirmasi dan {t.unsupported_count} kebutuhan tidak tercakup.",
            "Kandidat yang belum dinilai tidak dihitung sebagai penyedia. Ketiadaan bukti tidak menunjukkan ketidakmampuan.",
        ],
    )
