"""Bandingkan jalur Aji, mesin pencarian, dan fakta asal tanpa mengubah graf."""

from pathlib import Path
from streamlit.testing.v1 import AppTest
from rsbp_team import load_snapshot, search_teams
from src.neo4j_client import snapshot
from src.explainer import evidence
from src import rules, simulation
from src.network_eval import build_project_snapshot, load_graph_from_cypher
from src.scenario import scenario_record
from ui.page_simulation import build_pyvis_html
from src.csv_graph import validated_graph

ds = load_snapshot()
P = "project:demo"


def test_data_import():
    g = validated_graph()
    assert sum(len(x) for x in g["nodes"].values()) == 1879
    assert sum(len(x) for x in g["rels"].values()) == 10769


def test_table2_exhaustive():
    keys = "ABCDEF"
    a = search_teams(ds, P, pool=keys, top_n=100)
    b = search_teams(ds, P, pool=keys, mode="resilient")
    assert a.examined == 56 and a.full_coverage == 38
    assert {r.members for r in a.results[:3]} == {tuple(x) for x in ("DE", "DF", "EF")}
    assert b.best.members == tuple("DEF") and b.best.w == 1


def test_original_aji_snapshot_all_presets():
    graph = load_graph_from_cypher()
    for team in ds.teams.values():
        for sc in ds.scenarios:
            ss = build_project_snapshot(graph, team.project, sc)
            old = simulation.evaluate_team(ss, team.members)
            new = rules.evaluate_team(snapshot(ds, team.project, sc), team.members)
            assert (old.coverage, old.resilience_w) == (new.coverage, new.resilience_w)
            assert {
                r.competency_id: (r.h_count, r.u_count, r.status) for r in old.supports
            } == {
                r.competency_id: (r.h_count, r.u_count, r.status) for r in new.supports
            }


def test_evidence_and_changed_scenario():
    full = snapshot(ds, P, [])
    partial = snapshot(ds, P, ["E"])
    assert partial.scenario_id == "scenario:absent_E"
    rows = evidence(partial, "DE").evidence_items
    python = next(x for x in rows if x["competency_name"].startswith("Python"))
    assert python["competency_id"].startswith("http://data.europa.eu/")
    assert python["h_count"] == 0 and python["unavailable_candidates"] == ["E"]
    assert python["rule"] == "H = 0 dan U = 0"
    assert rules.evaluate_team(full, "DE").coverage == 1


def test_interactive_graph():
    html = build_pyvis_html(snapshot(ds, P), "DE", "E", replacement_code="F")
    assert "candidate:F" in html and "candidate:E" in html


def test_input_history():
    p = ds.project(P)
    key = ("D", p.requires[0])
    report = scenario_record(
        ds, p, ["E"], 2, "demo", "", {key: "owned"}, "2026-01-01T00:00:00", "Simulasi"
    )
    assert all(x["reason"] for x in report["requirements"])
    assert sum(x["assessed_at"] is not None for x in report["assessments"]) == 1


def test_ui_roundtrip():
    a = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "ui/app.py"), default_timeout=20
    ).run()
    assert not a.exception and not a.error
    a.button(key="compare").click().run()
    assert any("Dimas, Eka, Farhan" in m.value for m in a.get("html"))
    a.button(key="test_compact").click().run()
    assert a.selectbox(key="team_choice").value == "DE"
    a.button(key="project").click().run()
    a.multiselect[0].set_value(["D", "E"]).run()
    a.button(key="compare").click().run()
    a.button(key="custom_team").click().run()
    assert not set("DE").intersection(a.session_state["case"].pool)
    a.button(key="project").click().run()
    a.multiselect[0].set_value([]).run()
    a.button(key="compare").click().run()
    a.button(key="test_compact").click().run()
    assert a.selectbox(key="team_choice").value == "DE"
    assert any("66,67%" in e.value for e in a.get("html"))
    a.button(key="project").click().run()
    a.radio(key="cfg_pool").set_value("15 karyawan").run()
    a.button(key="compare").click().run()
    a.button(key="test_compact").click().run()
    assert not a.exception and a.selectbox(key="team_choice").value == "N"
