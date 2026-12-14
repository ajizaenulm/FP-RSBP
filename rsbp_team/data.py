"""Pemuat data: snapshot JSON (offline) dan Neo4j (live)."""

from __future__ import annotations

import json
from pathlib import Path

from .model import Dataset, ExampleTeam, ModelError, Project

DEFAULT_SNAPSHOT = Path(__file__).resolve().parent.parent / "data" / "snapshot.json"


def _build(
    candidates, competencies, assessment_rows, projects, teams, scenarios
) -> Dataset:
    assessments: dict[tuple[str, str], str] = {}
    for cand, skill, status in assessment_rows:
        key = (cand, skill)
        if key in assessments and assessments[key] != status:
            raise ModelError(
                f"Penilaian aktif bertentangan untuk {cand} / {skill}: "
                f"{assessments[key]} vs {status}"
            )
        assessments[key] = status
    return Dataset(
        candidates=dict(candidates),
        competencies=dict(competencies),
        assessments=assessments,
        projects=projects,
        teams=teams,
        scenarios={sid: frozenset(v["unavailable"]) for sid, v in scenarios.items()},
        scenario_names={sid: v["name"] for sid, v in scenarios.items()},
    )


def load_snapshot(path: str | Path = DEFAULT_SNAPSHOT) -> Dataset:
    raw = json.loads(Path(path).read_text(encoding="utf8"))
    if not raw.get("availability_complete", False):
        raise ModelError("Data ketersediaan tidak lengkap pada snapshot")
    projects = {
        pid: Project(pid, p["name"], tuple(p["requires"]), tuple(sorted(p["eligible"])))
        for pid, p in raw["projects"].items()
    }
    teams = {
        tid: ExampleTeam(tid, t["name"], t["project"], tuple(t["members"]))
        for tid, t in raw["teams"].items()
    }
    rows = [(a["candidate"], a["competency"], a["status"]) for a in raw["assessments"]]
    return _build(
        raw["candidates"], raw["competencies"], rows, projects, teams, raw["scenarios"]
    )


class Neo4jRepository:
    """Ambil fakta dari graph RSBP (skema pada RSBP_ALL_IN_ONE.cypher).

    Cypher hanya dipakai untuk mengambil fakta; kombinasi diperiksa di modul Python
    pada snapshot data yang sama (proposal bagian 4.4).
    """

    Q_CANDIDATES = "MATCH (c:Candidate) RETURN c.code AS code, c.name AS name"
    Q_ASSESSMENTS = (
        "MATCH (c:Candidate)-[:HAS_ASSESSMENT]->(a:Assessment)-[:ABOUT_COMPETENCY]->(s:Competency) "
        "RETURN c.code AS code, s.id AS skill, s.name AS skillName, a.status AS status"
    )
    Q_PROJECTS = (
        "MATCH (p:Project) OPTIONAL MATCH (p)-[:REQUIRES_COMPETENCY]->(s:Competency) "
        "RETURN p.id AS id, p.name AS name, collect(DISTINCT [s.id, s.name]) AS requires"
    )
    Q_ELIGIBLE = (
        "MATCH (p:Project)-[:ELIGIBLE_CANDIDATE]->(c:Candidate) "
        "RETURN p.id AS project, collect(DISTINCT c.code) AS eligible"
    )
    Q_TEAMS = (
        "MATCH (t:Team)-[:FOR_PROJECT]->(p:Project) OPTIONAL MATCH (t)-[:HAS_MEMBER]->(c:Candidate) "
        "RETURN t.id AS id, t.name AS name, p.id AS project, collect(DISTINCT c.code) AS members"
    )
    Q_AVAILABILITY = (
        "MATCH (sc:Scenario) OPTIONAL MATCH (c:Candidate)-[r:AVAILABLE_IN]->(sc) "
        "RETURN sc.id AS id, sc.name AS name, collect({code: c.code, available: r.available}) AS rows"
    )

    def __init__(
        self,
        uri="bolt://localhost:7687",
        user="neo4j",
        password="neo4j",
        database="neo4j",
    ):
        from neo4j import (
            GraphDatabase,
        )  # impor lambat agar modul tetap bisa dipakai tanpa driver

        self._driver = GraphDatabase.driver(uri, auth=(user, password))
        self._database = database

    def close(self) -> None:
        self._driver.close()

    def load(self) -> Dataset:
        with self._driver.session(database=self._database) as session:
            return session.execute_read(self._read)

    def _read(self, tx):
        def run(query):
            return tx.run(query).data()

        candidates = {r["code"]: r["name"] for r in run(self.Q_CANDIDATES)}
        if not candidates:
            raise ModelError(
                "Graph kosong: jalankan RSBP_ALL_IN_ONE.cypher terlebih dahulu"
            )
        competencies: dict[str, str] = {}
        rows = []
        for r in run(self.Q_ASSESSMENTS):
            competencies[r["skill"]] = r["skillName"]
            rows.append((r["code"], r["skill"], r["status"]))
        eligible = {r["project"]: sorted(r["eligible"]) for r in run(self.Q_ELIGIBLE)}
        projects = {}
        for r in run(self.Q_PROJECTS):
            reqs = [(sid, name) for sid, name in r["requires"] if sid]
            competencies.update(dict(reqs))
            projects[r["id"]] = Project(
                r["id"],
                r["name"],
                tuple(s for s, _ in reqs),
                tuple(eligible.get(r["id"], ())),
            )
        teams = {
            r["id"]: ExampleTeam(
                r["id"], r["name"], r["project"], tuple(sorted(r["members"]))
            )
            for r in run(self.Q_TEAMS)
        }
        scenarios = {}
        for r in run(self.Q_AVAILABILITY):
            known = {x["code"] for x in r["rows"] if x["code"]}
            if (
                known != set(candidates)
                or len(r["rows"]) != len(known)
                or any(type(x["available"]) is not bool for x in r["rows"])
            ):
                raise ModelError(f"Ketersediaan tidak lengkap pada skenario {r['id']}")
            scenarios[r["id"]] = {
                "name": r["name"],
                "unavailable": [
                    x["code"] for x in r["rows"] if x["available"] is False
                ],
            }
        return _build(candidates, competencies, rows, projects, teams, scenarios)
