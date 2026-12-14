"""python -m src.data_audit <direktori CSV ESCO v1.2.1>"""

from pathlib import Path
import csv, json, sys, hashlib
from collections import Counter
from scripts.export_snapshot import parse_blocks, build_snapshot

root = Path(__file__).resolve().parents[1]


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def load_csv(file):
    with file.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def audit(raw):
    out = root / "data/clean"
    out.mkdir(exist_ok=True)
    cypher = root / "RSBP_ALL_IN_ONE.cypher"
    graph = parse_blocks(cypher.read_text(encoding="utf8"))
    assert build_snapshot(graph) == json.loads(
        (root / "data/snapshot.json").read_text(encoding="utf8")
    )
    nodes, rels = graph["nodes"], graph["rels"]
    ids = [i["id"] for v in nodes.values() for i in v]
    assert len(ids) == len(set(ids))
    endpoints = {r[j] for v in rels.values() for r in v for j in ("start", "end")}
    assert endpoints <= set(ids)
    conflicts = []

    def clean(name):
        rows = list(load_csv(raw / name))
        by = {}
        for i, x in sorted(
            enumerate(rows, 2), key=lambda row: (row[1]["modifiedDate"], row[0])
        ):
            uid = x["conceptUri"]
            if uid in by:
                j, old = by[uid]
                conflicts.append(
                    dict(
                        file=name,
                        uri=uid,
                        previous=j,
                        selected=i,
                        oldDate=old["modifiedDate"],
                        newDate=x["modifiedDate"],
                        changed="|".join(k for k in x if old[k] != x[k]),
                    )
                )
            by[uid] = (i, x)
        return {k: v[1] for k, v in by.items()}

    jobs = clean("occupations_en.csv")
    skills = clean("skills_en.csv")
    ict = {k for k, v in jobs.items() if v["iscoGroup"][:2] in ("25", "35")}
    req = [
        v
        for v in load_csv(raw / "occupationSkillRelations_en.csv")
        if v["occupationUri"] in ict
    ]
    direct = {v["skillUri"] for v in req}
    cids = {n["id"] for n in nodes["Competency"]}
    assert ict == {n["id"] for n in nodes["Occupation"]}
    assert direct == {
        n["id"] for n in nodes["Competency"] if n["properties"]["directICT"]
    }
    assert Counter(
        (r["occupationUri"], r["skillUri"], r["relationType"]) for r in req
    ) == Counter(
        (r["start"], r["end"], r["properties"]["importance"])
        for r in rels["REQUIRES_COMPETENCY"]
        if r["start"] in ict
    )
    anc = direct.copy()
    while True:
        more = {r["end"] for r in rels["BROADER"] if r["start"] in anc} - anc
        if not more:
            break
        anc.update(more)
    assert cids <= anc
    catalogue = [
        dict(uri=k, name=skills[k]["preferredLabel"], skill_type=skills[k]["skillType"])
        for k in sorted(direct)
    ]
    write_csv(out / "catalog.csv", catalogue)
    write_csv(out / "skills.csv", [skills[k] for k in sorted(cids)])
    write_csv(out / "occupations.csv", [jobs[k] for k in sorted(ict)])
    write_csv(out / "relations.csv", req)
    write_csv(out / "duplicates.csv", conflicts)
    counts = dict(
        nodes={k: len(v) for k, v in nodes.items()},
        edges={k: len(v) for k, v in rels.items()},
        unique_jobs=len(jobs),
        unique_skills=len(skills),
        duplicate_rows=len(conflicts),
        direct=len(direct),
        extra_ancestors=len(cids - direct),
        missing_type=sum(not skills[k]["skillType"] for k in direct),
        relations=Counter(r["relationType"] for r in req),
        sha256={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [*sorted(raw.glob("*.csv")), cypher]
        },
    )
    (root / "docs/audit.json").write_text(json.dumps(counts, indent=2), encoding="utf8")
    print({k: v for k, v in counts.items() if k != "sha256"})


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
