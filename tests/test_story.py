"""Konsistensi tindakan pengguna, persentase, nama dan bukti hasil."""

from pathlib import Path
import json
import pytest
from streamlit.testing.v1 import AppTest
from rsbp_team import evaluate
from ui.page_simulation import states_file, build_subgraph_dot
from src.neo4j_client import snapshot
from ui.presentation import PEOPLE
from bs4 import BeautifulSoup


def app():
    return AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20
    ).run()


def page(a):
    assert not a.exception and not a.error
    return BeautifulSoup(" ".join(h.value for h in a.get("html")), "html.parser")


def meters(a):
    return [x.text for x in page(a).select(".meter strong")]


def demo(many=False, blocked=None):
    a = app()
    if many:
        a.radio(key="cfg_pool").set_value("15 karyawan").run()
    if blocked:
        a.multiselect[0].set_value(blocked).run()
    a.button(key="compare").click().run()
    a.button(key="test_compact").click().run()
    return a


def test_recalculate_and_remove():
    a = demo()
    assert meters(a) == ["100%", "66,67%"]
    assert a.selectbox(key="rep_DE_E").options == [
        "Tanpa pengganti",
        "Andi (A)",
        "Farhan (F)",
    ]
    a.selectbox(key="rep_DE_E").set_value("F").run()
    assert meters(a) == ["100%", "66,67%", "100%"]
    assert "Farhan" in page(a).select_one(".tip").text
    assert "Farhan" in a.get("graphviz_chart")[0].proto.spec
    a.selectbox(key="rep_DE_E").set_value("").run()
    assert meters(a) == ["100%", "66,67%"]


def test_no_loss_and_clear_previous_choice():
    a = demo()
    a.selectbox(key="rep_DE_E").set_value("A").run()
    a.selectbox(key="team_choice").set_value("DEF").run()
    assert meters(a) == ["100%", "100%"]
    assert a.selectbox(key="rep_DEF_E").disabled
    assert "Farhan" in page(a).select_one(".tip").text
    a.selectbox(key="team_choice").set_value("DE").run()
    assert meters(a) == ["100%", "66,67%"]


@pytest.mark.parametrize(
    "replacement,expected", [("B", "66,67%"), ("L", "100%"), ("N", "100%")]
)
def test_two_lost_skills(replacement, expected):
    a = demo(True)
    a.selectbox(key="team_choice").set_value("AD").run()
    a.selectbox(key="rep_AD_D").set_value(replacement).run()
    assert meters(a) == ["100%", "33,33%", expected]
    if replacement == "B":
        assert "Pengujian aplikasi" in page(a).select_one(".tip").text


def test_no_single_replacement():
    a = demo(True, ["L", "N"])
    a.selectbox(key="team_choice").set_value("AD").run()
    assert a.warning and "Tidak ada satu" in a.warning[0].value
    assert all(PEOPLE[k] not in str(a.selectbox(key="rep_AD_D").options) for k in "LN")


def test_unavailable_and_restart():
    a = app()
    a.multiselect[0].set_value(list("ABCDEF")).run()
    assert a.warning and not a.exception and len(a.button) == 1
    a.button(key="reset").click().run()
    assert a.multiselect[0].value == []
    assert len(page(a).select("tbody tr")) == 6


def test_one_person_limit():
    a = app()
    a.slider[0].set_value(1).run()
    a.button(key="compare").click().run()
    assert a.warning and "batas 1" in a.warning[0].value
    a.button(key="custom_team").click().run()
    a.multiselect[0].set_value(["D"]).run()
    assert meters(a) == ["66,67%", "0%"]


def test_export():
    s = demo().session_state["case"]
    assert len(s.pool) == 6
    ev = evaluate(s.ds, s.pid, "DF", s.blocked + ("E",))
    d = json.loads(states_file(s, ("D", "E"), "E", "F", [("Akhir", ev)]))
    assert d["states"][0]["covered"] == 3
    assert d["states"][0]["active"] == ["D", "F"]
    assert "password" not in str(d).lower()
    assert d["excluded_at_start"] == [] and d["group"] == list("ABCDEF")
    dot = build_subgraph_dot(snapshot(s.ds, s.pid, s.blocked), "DE", "E", "F")
    assert "H=0" not in dot


@pytest.mark.parametrize("pid", ["project:automation", "project:data_model"])
def test_other_projects(pid):
    a = app()
    a.selectbox(key="cfg_project").set_value(pid).run()
    a.button(key="compare").click().run()
    a.button(key="test_compact").click().run()
    assert meters(a)[0] == "100%"


def test_unsupported_unknown():
    a = demo(True)
    a.selectbox(key="team_choice").set_value("O").run()
    assert meters(a) == ["0%", "0%"]
    a.radio(key="evidence_2").set_value("Tim awal").run()
    assert "Perlu penilaian" in page(a).text
