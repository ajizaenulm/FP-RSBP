"""Uji acuan tetap dan perhitungan jaringan. Jalankan dari root proyek."""

import csv, json
from collections import Counter
from pathlib import Path
from rsbp_team import load_snapshot, evaluate, resilience, search_teams
from rsbp_team.model import BACKUP, SINGLE, SINGLE_UNCERTAIN, UNCONFIRMED, UNSUPPORTED
from src.coverage_graph import network

ROOT = Path(__file__).resolve().parents[1]
LABELS = {
    "B": BACKUP,
    "S": SINGLE,
    "P": SINGLE_UNCERTAIN,
    "?": UNCONFIRMED,
    "X": UNSUPPORTED,
}
NAMES = {
    "Python": "Python (computer programming)",
    "SQL": "SQL",
    "Tests": "execute software tests",
}


def ratio(n, d):
    return n / d if d else None


def measure(ds):
    cm = Counter()
    details = []
    with (ROOT / "tests/golden.csv").open(encoding="utf8") as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            ev = evaluate(ds, "project:demo", row["team"], list(row["absent"]))
            outputs = {r.name: r.status for r in ev.requirements}
            for key, name in NAMES.items():
                truth = LABELS[row[key]]
                pred = outputs[name]
                cm[truth, pred] += 1
                details.append([i, row["team"], row["absent"], name, truth, pred])
    metrics = {}
    for k in LABELS.values():
        tp = cm[k, k]
        fp = sum(v for (a, b), v in cm.items() if b == k and a != k)
        fn = sum(v for (a, b), v in cm.items() if a == k and b != k)
        metrics[k] = dict(
            tp=tp, fp=fp, fn=fn, precision=ratio(tp, tp + fp), recall=ratio(tp, tp + fn)
        )
    return metrics, details


def main():
    ds = load_snapshot()
    docs = ROOT / "docs"
    metrics, details = measure(ds)
    with (docs / "predictions.csv").open("w", newline="", encoding="utf8") as f:
        csv.writer(f, lineterminator="\n").writerows(
            [["case", "team", "absent", "skill", "expected", "predicted"]] + details
        )
    graphs = []
    for tid, t in ds.teams.items():
        for sc in ds.scenarios:
            r = resilience(ds, t.project, t.members, sc)
            graphs.append(dict(tim=tid, skenario=sc, W=str(r.w), **network(r.baseline)))
    (docs / "networks.json").write_text(json.dumps(graphs, indent=2), encoding="utf8")
    rep = search_teams(ds, "project:demo", top_n=2000, require_full=False)
    sizes = []
    for k in range(1, 5):
        rows = [r for r in rep.results if r.size == k]
        sizes.append(
            [k, len(rows), sum(r.is_full for r in rows), sum(r.w == 1 for r in rows)]
        )
    summary = dict(metrics=metrics, decisions=len(details), sizes=sizes)
    (docs / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    print(summary)
    assert len(details) == 90 and all(r[-2] == r[-1] for r in details)


if __name__ == "__main__":
    main()
