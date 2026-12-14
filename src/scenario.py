"""Catatan skenario pengguna. Data awal tidak diubah saat pengguna menyimpan JSON."""

import csv
from pathlib import Path


def reasons():
    path = Path(__file__).resolve().parents[1] / "data/synthetic/reasons.csv"
    with path.open(encoding="utf8", newline="") as f:
        return {
            (x["project_id"], x["competency_uri"]): x["reason"]
            for x in csv.DictReader(f)
        }


def scenario_record(
    ds, project, absent, limit, source, custom_reason, changes, assessed_at, proof
):
    mapping = reasons()
    return dict(
        project=project.id,
        source=source,
        synthetic=True,
        team_limit=limit,
        unavailable=sorted(absent),
        eligible=list(project.eligible),
        requirements=[
            dict(
                uri=u,
                skill=ds.short(u),
                reason=custom_reason or mapping.get((project.id, u)) or None,
            )
            for u in project.requires
        ],
        assessments=[
            dict(
                candidate=c,
                uri=u,
                status=ds.status(c, u),
                assessed_at=assessed_at if (c, u) in changes else None,
                evidence=proof
                if (c, u) in changes
                else ("Data sintetis bawaan" if (c, u) in ds.assessments else None),
            )
            for c in project.eligible
            for u in project.requires
        ],
    )
