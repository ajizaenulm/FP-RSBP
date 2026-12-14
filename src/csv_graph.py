"""Susun graf dari dua kelompok CSV dan metadata/hierarki Cypher bawaan."""

from .data_audit import root, load_csv
from scripts.export_snapshot import parse_blocks


def csv_graph():
    ref = parse_blocks((root / "RSBP_ALL_IN_ONE.cypher").read_text(encoding="utf8"))
    nodes, edges = ref["nodes"], ref["rels"]

    def rows(name, folder="synthetic"):
        return list(load_csv(root / "data" / folder / (name + ".csv")))

    def boolean(x):
        return {"True": True, "False": False}[x]

    def edge(start, end, **props):
        return {"start": start, "end": end, "properties": props}

    for kind, stem in [("Occupation", "occupations"), ("Competency", "skills")]:
        metadata = {r["id"]: r["properties"] for r in nodes[kind]}
        result = []
        for r in rows(stem, "clean"):
            uri = r["conceptUri"]
            props = dict(
                metadata[uri], name=r["preferredLabel"], modifiedDate=r["modifiedDate"]
            )
            result.append(dict(id=uri, properties=props))
        nodes[kind] = result
    for kind, stem, key, fields in [
        ("Candidate", "candidates", "candidate_id", {"name": "name", "code": "code"}),
        ("Project", "projects", "project_id", {"name": "name"}),
        ("Team", "teams", "team_id", {"name": "name", "origin": "origin"}),
        (
            "Assessment",
            "assessments",
            "assessment_id",
            {"name": "label", "status": "status", "evidence": "evidence"},
        ),
        (
            "Scenario",
            "scenarios",
            "scenario_id",
            {"name": "name", "absentCode": "absent_code"},
        ),
    ]:
        nodes[kind] = [
            dict(
                id=r[key],
                properties=dict(
                    {k: r[v] for k, v in fields.items()},
                    synthetic=boolean(r["synthetic"]),
                ),
            )
            for r in rows(stem)
        ]
    for rel, stem, start, end in [
        ("HAS_ASSESSMENT", "assessments", "candidate_id", "assessment_id"),
        ("ABOUT_COMPETENCY", "assessments", "assessment_id", "competency_uri"),
        ("HAS_MEMBER", "team_members", "team_id", "candidate_id"),
        ("FOR_PROJECT", "teams", "team_id", "project_id"),
    ]:
        edges[rel] = [edge(r[start], r[end]) for r in rows(stem)]
    edges["AVAILABLE_IN"] = [
        edge(r["candidate_id"], r["scenario_id"], available=boolean(r["available"]))
        for r in rows("availability")
    ]
    edges["REQUIRES_COMPETENCY"] = [
        edge(
            r["occupationUri"],
            r["skillUri"],
            importance=r["relationType"],
            source="ESCO 1.2.1",
        )
        for r in rows("relations", "clean")
    ] + [
        edge(
            r["project_id"],
            r["competency_uri"],
            importance=r["importance"],
            source=r["source"],
        )
        for r in rows("project_requirements")
    ]
    return ref


def validated_graph():
    graph = csv_graph()
    base = parse_blocks((root / "RSBP_ALL_IN_ONE.cypher").read_text(encoding="utf8"))
    for part, groups in base.items():
        for name, expected in groups.items():

            def key(r):
                return (r.get("id"), r.get("start"), r.get("end"))

            if sorted(graph[part][name], key=key) != sorted(expected, key=key):
                raise ValueError(
                    f"Data {name} berbeda antara CSV dan Cypher. Selaraskan sebelum impor."
                )
    return graph


def insert_graph(tx, graph):
    # Jenis simpul/relasi diverifikasi terhadap skrip bawaan sebelum pemanggilan.
    import re

    for kind, records in graph["nodes"].items():
        if not re.fullmatch("[A-Za-z]+", kind):
            raise ValueError(kind)
        labels = kind + (
            ":Concept"
            if kind in ("Occupation", "Competency", "SkillGroup", "ISCOGroup")
            else ""
        )
        tx.run(
            "UNWIND $rows AS row CREATE (n:Entity:"
            + labels
            + " {id:row.id}) SET n += row.properties",
            rows=records,
        ).consume()
    for kind, records in graph["rels"].items():
        if not re.fullmatch("[A-Z_]+", kind):
            raise ValueError(kind)
        tx.run(
            "UNWIND $rows AS row MATCH (a:Entity {id:row.start}),(b:Entity {id:row.end}) CREATE (a)-[r:"
            + kind
            + "]->(b) SET r += row.properties",
            rows=records,
        ).consume()
