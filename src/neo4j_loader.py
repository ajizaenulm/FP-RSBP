"""Impor opsional untuk instans terpisah, lalu bandingkan basis data dengan snapshot."""

import argparse, os, re
from dotenv import load_dotenv
from rsbp_team import Neo4jRepository, load_snapshot, search_teams, evaluate
from src.data_audit import root


def check(repo, do_import=False, from_csv=False):
    from src.csv_graph import validated_graph, insert_graph

    graph = validated_graph() if from_csv else None
    do_import = do_import or from_csv
    with repo._driver.session(database=repo._database) as s:
        if do_import and s.run("MATCH (n) RETURN count(n) AS n").single()["n"]:
            raise ValueError("Gunakan database kosong untuk impor.")
        statements = re.split(
            r"(?m)^// RSBP_BLOCK [0-9]+",
            (root / "RSBP_ALL_IN_ONE.cypher").read_text(encoding="utf8"),
        )[1:]
        print(
            s.run(
                "CALL dbms.components() YIELD name,versions RETURN name,versions"
            ).data()
        )
        for i, stmt in enumerate(statements, 1):
            if not do_import and i not in (62, 63, 64):
                continue
            if from_csv and 5 <= i <= 61:
                if i == 5:
                    s.execute_write(insert_graph, graph)
                continue
            res = s.run(stmt.strip().rstrip(";"))
            if i in (62, 63, 64):
                rows = res.data()
                print(i, rows)
                if i == 62:
                    assert rows[0]["totalNodes"] == 1879
                elif i == 63:
                    assert rows[0]["totalRelationships"] == 10769
                else:
                    assert len(rows) == 9 and all(r["violations"] == 0 for r in rows)
            else:
                res.consume()
        if do_import:
            s.run("CALL db.awaitIndexes(90)").consume()
        indexes = {
            r["name"]
            for r in s.run(
                "SHOW INDEXES YIELD name,state WHERE state='ONLINE' RETURN name"
            )
        }
        assert {
            "concept_name",
            "occupation_isco",
            "assessment_status",
            "entity_id",
        } <= indexes
        print(
            "Constraint dan indeks aktif. Sumber:",
            "CSV" if from_csv else "Cypher" if do_import else "graf yang tersedia",
        )
        live = repo.load()
        snap = load_snapshot()
        for attr in (
            "candidates",
            "competencies",
            "assessments",
            "scenarios",
            "teams",
            "scenario_names",
        ):
            assert getattr(live, attr) == getattr(snap, attr), attr
        n = 0
        for pid, p in snap.projects.items():
            assert set(live.projects[pid].requires) == set(p.requires)
            assert live.projects[pid].eligible == p.eligible
            for sc in snap.scenarios:
                for mode in ("compact", "resilient"):
                    a, b = [
                        search_teams(ds, pid, sc, mode=mode, top_n=1940)
                        for ds in (live, snap)
                    ]
                    assert (a.examined, a.full_coverage, a.results) == (
                        b.examined,
                        b.full_coverage,
                        b.results,
                    )
                    n += 1
        print("Pencarian Neo4j vs JSON sesuai:", n)

        def query(name):
            return (root / "neo4j/queries" / (name + ".cypher")).read_text(
                encoding="utf8"
            )

        cat = s.run(query("katalog"), keyword="").data()
        assert len(cat) == 1158
        s.run(
            query("visualisasi_demo"),
            teamId="team:compact",
            scenarioId="scenario:absent_E",
        ).consume()
        for pid, proj in snap.projects.items():
            rows = s.run(query("kebutuhan"), projectId=pid).data()
            assert {r["uri"] for r in rows} == set(proj.requires)
        loss = s.run(
            query("absensi"),
            teamId="team:compact",
            scenarioId="scenario:baseline",
            absentCode="E",
        ).data()
        assert len(loss) == 3 and [r["skill"] for r in loss if r["lost"]] == [
            "Python (computer programming)"
        ]
        assert all(
            r["violations"] == 0
            for r in s.run(query("integrity_checks").rstrip().rstrip(";"))
        )
        alternatives = s.run(
            query("alternatif"),
            teamId="team:compact",
            scenarioId="scenario:baseline",
            absentCode="E",
        ).data()
        assert {r["code"] for r in alternatives if r["category"] == "full"} == set(
            "AFHMN"
        )
        assert any(
            s.run(query("hierarki"), uri=x).data()
            for x in snap.projects["project:demo"].requires
        )
        print(
            "Kebutuhan, absensi, visualisasi, alternatif, hierarki dan integritas sesuai."
        )
        n = 0
        for tid, t in live.teams.items():
            for sc in live.scenarios:
                ev = evaluate(live, t.project, t.members, sc)
                got = s.run(query("dukungan"), teamId=tid, scenarioId=sc).data()
                assert {
                    r["uri"]: (sorted(r["providers"]), sorted(r["pending"]))
                    for r in got
                } == {
                    r.skill: (sorted(r.providers), sorted(r.unknown))
                    for r in ev.requirements
                }
                n += 1
        print(
            "Dukungan Cypher vs Python sesuai:",
            n,
            "konteks. Kompetensi langsung:",
            len(cat),
        )


if __name__ == "__main__":
    load_dotenv(root / ".env")
    if not __debug__:
        raise RuntimeError("Jalankan pemeriksaan tanpa opsi -O.")
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--import-empty", action="store_true")
    mode.add_argument("--import-csv", action="store_true")
    parser.add_argument(
        "--uri", default=os.getenv("NEO4J_URI", "bolt://localhost:7687")
    )
    parser.add_argument("--database", default=os.getenv("NEO4J_DATABASE", "neo4j"))
    args = parser.parse_args()
    repo = Neo4jRepository(
        args.uri,
        os.getenv("NEO4J_USER", "neo4j"),
        os.getenv("NEO4J_PASSWORD", ""),
        args.database,
    )
    try:
        check(repo, args.import_empty, args.import_csv)
    finally:
        repo.close()
