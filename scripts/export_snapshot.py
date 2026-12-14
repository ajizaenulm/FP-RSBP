"""Ekspor snapshot ringkas (JSON) dari RSBP_ALL_IN_ONE.cypher.

Snapshot hanya memuat fakta yang dipakai keputusan: kandidat, kompetensi yang
dirujuk proyek/penilaian, penilaian, proyek, kandidat yang memenuhi syarat, tim
contoh, dan skenario ketersediaan. Katalog ESCO penuh tetap berada di Neo4j.

Pemakaian:
    python scripts/export_snapshot.py RSBP_ALL_IN_ONE.cypher data/snapshot.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def parse_blocks(text: str) -> dict:
    data: dict = {"nodes": {}, "rels": {}}
    for block in re.split(r"\n(?=// RSBP_BLOCK \d+)", text):
        m = re.search(r"// (nodes|relationships) (\w+), rows", block)
        um = re.search(r"UNWIND (\[.*\]) AS row", block, re.S)
        if not m or not um:
            continue
        kind, name = m.groups()
        js = re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', um.group(1))
        data["nodes" if kind == "nodes" else "rels"].setdefault(name, []).extend(
            json.loads(js)
        )
    return data


def build_snapshot(raw: dict) -> dict:
    nodes, rels = raw["nodes"], raw["rels"]
    comp_all = {r["id"]: r["properties"] for r in nodes["Competency"]}
    code_of = {r["id"]: r["properties"]["code"] for r in nodes["Candidate"]}
    status_of = {r["id"]: r["properties"]["status"] for r in nodes["Assessment"]}
    skill_of = {r["start"]: r["end"] for r in rels["ABOUT_COMPETENCY"]}

    assessments, seen = [], {}
    for r in rels["HAS_ASSESSMENT"]:
        cand, aid = code_of[r["start"]], r["end"]
        key = (cand, skill_of[aid])
        if key in seen and seen[key] != status_of[aid]:
            raise SystemExit(f"Penilaian aktif bertentangan untuk {key}")
        seen[key] = status_of[aid]
    assessments = [
        {"candidate": c, "competency": s, "status": st}
        for (c, s), st in sorted(seen.items())
    ]

    projects = {}
    for r in nodes["Project"]:
        projects[r["id"]] = {
            "name": r["properties"]["name"],
            "requires": [],
            "eligible": [],
        }
    for r in rels["REQUIRES_COMPETENCY"]:
        if r["start"] in projects:
            projects[r["start"]]["requires"].append(r["end"])
    for r in rels["ELIGIBLE_CANDIDATE"]:
        projects[r["start"]]["eligible"].append(code_of[r["end"]])

    teams = {}
    for r in nodes["Team"]:
        teams[r["id"]] = {
            "name": r["properties"]["name"],
            "project": None,
            "members": [],
        }
    for r in rels["FOR_PROJECT"]:
        teams[r["start"]]["project"] = r["end"]
    for r in rels["HAS_MEMBER"]:
        teams[r["start"]]["members"].append(code_of[r["end"]])

    scenarios = {
        r["id"]: {"name": r["properties"]["name"], "unavailable": []}
        for r in nodes["Scenario"]
    }
    availability_rows = set()
    for r in rels["AVAILABLE_IN"]:
        availability_rows.add((code_of[r["start"]], r["end"]))
        if not r["properties"]["available"]:
            scenarios[r["end"]]["unavailable"].append(code_of[r["start"]])

    used = {a["competency"] for a in assessments}
    for p in projects.values():
        used.update(p["requires"])
    return {
        "source": "RSBP_ALL_IN_ONE.cypher (ESCO 1.2.1 en + fixture sintetis)",
        "synthetic_note": "Kandidat, penilaian, proyek, tim, dan ketersediaan bersifat sintetis.",
        "candidates": {
            r["properties"]["code"]: r["properties"]["name"] for r in nodes["Candidate"]
        },
        "competencies": {u: comp_all[u]["name"] for u in sorted(used)},
        "assessments": assessments,
        "projects": projects,
        "teams": teams,
        "scenarios": scenarios,
        "availability_complete": len(availability_rows)
        == len(code_of) * len(scenarios),
    }


if __name__ == "__main__":
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/snapshot.json")
    snap = build_snapshot(parse_blocks(src.read_text(encoding="utf8")))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf8")
    print(
        f"Snapshot ditulis ke {dst}: {len(snap['candidates'])} kandidat, "
        f"{len(snap['assessments'])} penilaian, {len(snap['projects'])} proyek, "
        f"{len(snap['teams'])} tim, {len(snap['scenarios'])} skenario"
    )
