from pathlib import Path
import pytest
from rsbp_team import (
    load_snapshot,
    search_teams,
    evaluate,
    simulate_absence,
    ModelError,
)
from scripts.evaluate_project import measure, ratio
from src.coverage_graph import network
from src.neo4j_client import snapshot
from src.optimizer import recommend
from src.rules import evaluate_team
from src.explainer import evidence
from src.simulation import simulate_absence as simulate_snapshot
from streamlit.testing.v1 import AppTest

ds = load_snapshot()
p = "project:demo"
snap = snapshot(ds, p)


def test_legacy():
    x = evaluate_team(snap, "DE")
    assert x.resilience_w == 2 / 3 and x.single_provider_count == 2
    assert any(s.status == "backed_up" for s in x.supports)
    assert len(evidence(snap, "DE").evidence_items) == 3
    assert recommend(snap)[0].members == ("N",)
    assert recommend(snap, "resilient")[0].resilience_w == 1
    assert (
        len(
            [
                x
                for x in simulate_snapshot(snap, "DE", "E").replacements
                if x.replacement_type == "full"
            ]
        )
        == 5
    )


def test_golden():
    metrics, details = measure(ds)
    assert len(details) == 90 and len(metrics) == 5
    assert all(a[-2] == a[-1] for a in details)
    assert ratio(0, 0) is None


def test_network_isolates():
    assert network(evaluate(ds, p, "DE"))["komponen"] == 1
    assert network(evaluate(ds, p, "DE", ["E"]))["komponen"] == 2
    assert network(evaluate(ds, p, "DEF"))["relasi"] == 6
    assert network(evaluate(ds, p, "O"))["komponen"] == 4


def test_invalid_members():
    with pytest.raises(ModelError):
        evaluate(ds, p, "ABCDE")
    with pytest.raises(ModelError):
        evaluate_team(snapshot(ds, p, limit=1), "DE")
    with pytest.raises(ModelError):
        simulate_absence(ds, p, "DEF", "D", max_members=2)
    with pytest.raises(ModelError):
        simulate_absence(ds, p, "DE", "E", ["E"])
    with pytest.raises(ModelError):
        search_teams(ds, p, ["E"], pool=["D", "E"])


def test_repeated_scenarios():
    seq = [evaluate(ds, p, "DE", s).coverage for s in [None, ["E"], None]]
    assert [float(x) for x in seq] == [1, 2 / 3, 1]


def app():
    return AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=18
    ).run()


def test_ui():
    a = app()
    assert not a.exception and not a.error
    assert a.dataframe[0].value.iloc[0]["Tim"] == "N"
    assert [v.value for v in a.metric][-4:-2] == ["100.00%", "66.67%"]
    a.slider[0].set_value(1).run()
    assert all(
        len(x.value) <= 1 for x in a.multiselect if x.label.startswith("Anggota")
    )
    a.slider[0].set_value(4).run()
    a.multiselect(key="eval:project:demo:4:team:compact").set_value(list("ABCDE")).run()
    assert a.error or all(
        len(x.value) <= 4 for x in a.multiselect if x.label.startswith("Anggota")
    )


def test_custom():
    a = app()
    next(c for c in a.selectbox if c.label == "Proyek").set_value(
        "project:custom"
    ).run()
    skills = a.multiselect(key="custom-skills")
    assert len(skills.options) == 1158
    from ui.page_input import catalog

    s = next(k for k, v in catalog().items() if v == "Haskell")
    skills.set_value([s]).run()
    assert a.warning and "Haskell" in a.warning[0].value and not a.exception
    a.checkbox[0].check().run()
    next(c for c in a.selectbox if c.label == "Kandidat A").set_value("owned").run()
    assert not a.exception and a.dataframe[0].value.iloc[0]["Tim"] == "A"
    a.checkbox[0].uncheck().run()
    assert a.warning
