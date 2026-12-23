"""Step 3, Step 4 & Step 6 — Pengujian otomatis verifikasi Cypher, data sintetis,
simulasi ketidakhadiran/pengganti, dan evaluasi struktur jaringan Knowledge Graph.

Branch : dev/aji
Owner  : Aji Zaenul Musthofa (5025241065)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest

from src.network_eval import (
    DEFAULT_CYPHER_PATH,
    EXPECTED_TOTAL_NODES,
    EXPECTED_TOTAL_RELATIONSHIPS,
    build_project_snapshot,
    evaluate_all_preset_teams,
    evaluate_team_network,
    export_synthetic_dataset,
    get_team_info,
    load_graph_from_cypher,
    summarize_graph_topology,
    verify_integrity,
)
from src.schemas import CandidateProfile, CompetencyRef, ProjectSnapshot
from src.simulation import (
    classify_support_status,
    evaluate_all_member_losses,
    evaluate_competency_support,
    evaluate_team,
    simulate_absence,
)
from ui.page_simulation import build_subgraph_dot

PYTHON_URI = "http://data.europa.eu/esco/skill/ccd0a1d9-afda-43d9-b901-96344886e14d"
SQL_URI = "http://data.europa.eu/esco/skill/598de5b0-5b58-4ea7-8058-a4bc4d18c742"
TESTS_URI = "http://data.europa.eu/esco/skill/913e7e83-b8f8-4574-b1ca-1b38f3fd974a"


@pytest.fixture(scope="module")
def graph_store():
    return load_graph_from_cypher(DEFAULT_CYPHER_PATH)


# ---------------------------------------------------------------------------
# 1. Verifikasi RSBP_ALL_IN_ONE.cypher & Cek Integritas (Step 3)
# ---------------------------------------------------------------------------

def test_cypher_exact_totals_and_schema(graph_store):
    summary = summarize_graph_topology(graph_store)
    assert summary["total_nodes"] == EXPECTED_TOTAL_NODES
    assert summary["total_relationships"] == EXPECTED_TOTAL_RELATIONSHIPS
    assert summary["constraints"] == 1
    assert summary["indexes"] == 3

    assert summary["nodes_by_label"] == {
        "Assessment": 75,
        "Candidate": 15,
        "Competency": 1325,
        "Dataset": 1,
        "ISCOGroup": 23,
        "Occupation": 97,
        "Project": 3,
        "Scenario": 16,
        "SkillGroup": 316,
        "Team": 8,
    }
    assert summary["relationships_by_type"] == {
        "ABOUT_COMPETENCY": 75,
        "AVAILABLE_IN": 240,
        "BROADER": 2481,
        "CLASSIFIED_AS": 97,
        "ELIGIBLE_CANDIDATE": 45,
        "FOR_PROJECT": 8,
        "FROM_DATASET": 1761,
        "HAS_ASSESSMENT": 75,
        "HAS_MEMBER": 17,
        "REQUIRES_COMPETENCY": 5970,
    }


def test_cypher_all_nine_integrity_checks_zero_violations(graph_store):
    checks = verify_integrity(graph_store)
    assert len(checks) == 9
    assert all(violations == 0 for violations in checks.values()), f"Pelanggaran ditemukan: {checks}"


# ---------------------------------------------------------------------------
# 2. Ekstraksi & Konsistensi Dataset Sintetis (Step 1)
# ---------------------------------------------------------------------------

def test_export_synthetic_dataset_matches_cypher(tmp_path: Path):
    manifest = export_synthetic_dataset(DEFAULT_CYPHER_PATH, output_dir=tmp_path)
    assert manifest["files"]["candidates.csv"]["rows"] == 15
    assert manifest["files"]["assessments.csv"]["rows"] == 75
    assert manifest["files"]["projects.csv"]["rows"] == 3
    assert manifest["files"]["project_requirements.csv"]["rows"] == 11
    assert manifest["files"]["teams.csv"]["rows"] == 8
    assert manifest["files"]["team_members.csv"]["rows"] == 17
    assert manifest["files"]["scenarios.csv"]["rows"] == 16
    assert manifest["files"]["availability.csv"]["rows"] == 240
    assert all(v == 0 for v in manifest["integrity_checks"].values())

    saved_manifest = json.loads((tmp_path / "synthetic_manifest.json").read_text(encoding="utf-8"))
    assert saved_manifest["source_file"] == "RSBP_ALL_IN_ONE.cypher"


# ---------------------------------------------------------------------------
# 3. Pengujian Simulasi Ketidakhadiran & Kandidat Pengganti (Step 4)
# ---------------------------------------------------------------------------

def test_tabel_3_support_status_classification():
    assert classify_support_status(2, 0) == "backed_up"
    assert classify_support_status(3, 1) == "backed_up"
    assert classify_support_status(1, 0) == "single_provider"
    assert classify_support_status(1, 2) == "single_provider_unconfirmed_backup"
    assert classify_support_status(0, 0) == "unsupported"
    assert classify_support_status(0, 1) == "unconfirmed"


def test_proposal_tabel_2_compact_vs_resilient(graph_store):
    snapshot = build_project_snapshot(graph_store, "project:demo", "scenario:baseline")

    _, compact_members = get_team_info(graph_store, "team:compact")
    assert compact_members == ("D", "E")
    compact_eval = evaluate_team(snapshot, compact_members)
    assert compact_eval.coverage == pytest.approx(1.0)
    assert compact_eval.single_provider_count == 2
    assert compact_eval.resilience_w == pytest.approx(2 / 3)

    # Saat E absen dari Tim E+D, Python kehilangan dukungan dan F adalah pengganti penuh
    impact_e = simulate_absence(snapshot, compact_members, "E")
    assert impact_e.coverage_before == pytest.approx(1.0)
    assert impact_e.coverage_after == pytest.approx(2 / 3)
    assert impact_e.newly_unsupported == ["Python (computer programming)"]
    full_codes = [opt.candidate_code for opt in impact_e.replacements if opt.replacement_type == "full"]
    assert "F" in full_codes
    assert "A" in full_codes
    assert "E" not in full_codes
    assert "D" not in full_codes

    # Saat D absen dari Tim E+D, execute software tests kehilangan dukungan
    impact_d = simulate_absence(snapshot, compact_members, "D")
    assert impact_d.coverage_after == pytest.approx(2 / 3)
    assert impact_d.newly_unsupported == ["execute software tests"]
    full_codes_d = [opt.candidate_code for opt in impact_d.replacements if opt.replacement_type == "full"]
    assert "F" in full_codes_d
    assert "C" in full_codes_d

    # Tim dengan cadangan E+D+F memiliki W = 1.0 dan tidak kehilangan dukungan saat 1 anggota absen
    _, resilient_members = get_team_info(graph_store, "team:resilient")
    assert resilient_members == ("D", "E", "F")
    resilient_eval = evaluate_team(snapshot, resilient_members)
    assert resilient_eval.coverage == pytest.approx(1.0)
    assert resilient_eval.single_provider_count == 0
    assert resilient_eval.resilience_w == pytest.approx(1.0)

    all_losses = evaluate_all_member_losses(snapshot, resilient_members)
    assert len(all_losses) == 3
    for loss in all_losses:
        assert loss.coverage_after == pytest.approx(1.0)
        assert loss.newly_unsupported == []
        assert loss.replacements == []


def test_uncertain_and_unknown_teams_preserve_open_world_distinction(graph_store):
    snapshot = build_project_snapshot(graph_store, "project:demo", "scenario:baseline")

    # team:uncertain = (A, G): A punya P, G punya Q dan status R = unknown
    _, uncertain_members = get_team_info(graph_store, "team:uncertain")
    uncertain_eval = evaluate_team(snapshot, uncertain_members)
    assert uncertain_eval.supported_count == 2
    assert uncertain_eval.unconfirmed_count == 1
    assert uncertain_eval.unsupported_count == 0
    assert uncertain_eval.coverage == pytest.approx(2 / 3)

    # team:unknown = (O): semua status unknown -> tidak diklaim unsupported, tapi unconfirmed
    _, unknown_members = get_team_info(graph_store, "team:unknown")
    unknown_eval = evaluate_team(snapshot, unknown_members)
    assert unknown_eval.supported_count == 0
    assert unknown_eval.unconfirmed_count == 3
    assert unknown_eval.unsupported_count == 0
    assert unknown_eval.resilience_w == pytest.approx(0.0)


def test_replacement_partial_none_and_max_team_size_rule():
    reqs = [
        CompetencyRef(id=PYTHON_URI, name="Python"),
        CompetencyRef(id=SQL_URI, name="SQL"),
        CompetencyRef(id=TESTS_URI, name="Testing"),
    ]
    cands = [
        # Anggota tim 4 orang (pada batas max_team_size=4)
        CandidateProfile(id="c:1", code="1", name="K1", available=True, assessments={PYTHON_URI: "owned", SQL_URI: "owned"}),
        CandidateProfile(id="c:2", code="2", name="K2", available=True, assessments={TESTS_URI: "owned"}),
        CandidateProfile(id="c:3", code="3", name="K3", available=True, assessments={}),
        CandidateProfile(id="c:4", code="4", name="K4", available=True, assessments={}),
        # Pengganti parsial (hanya punya Python, tidak punya SQL)
        CandidateProfile(id="c:5", code="5", name="K5", available=True, assessments={PYTHON_URI: "owned", SQL_URI: "developing"}),
        # Kandidat penuh tapi tidak tersedia -> tidak boleh dipilih
        CandidateProfile(id="c:6", code="6", name="K6", available=False, assessments={PYTHON_URI: "owned", SQL_URI: "owned"}),
    ]
    snap = ProjectSnapshot(
        project_id="p:test",
        project_name="Test",
        scenario_id="s:base",
        scenario_name="Base",
        required_competencies=reqs,
        candidates=cands,
        max_team_size=4,
    )

    # Sesuai aturan A4: tim 4 orang saat K1 absen -> (T \ {1}) U {5} tetap 4 <= 4 (diizinkan!)
    impact = simulate_absence(snap, ["1", "2", "3", "4"], "1")
    assert impact.newly_unsupported == ["Python", "SQL"]
    assert len(impact.replacements) == 1
    assert impact.replacements[0].candidate_code == "5"
    assert impact.replacements[0].replacement_type == "partial"
    assert impact.replacements[0].recovered_competencies == ["Python"]
    assert impact.replacements[0].remaining_unsupported == ["SQL"]

    # Jika tidak ada kandidat eksternal yang tersedia -> replacement_type == "none"
    snap_no_rep = ProjectSnapshot(
        project_id="p:test",
        project_name="Test",
        scenario_id="s:base",
        scenario_name="Base",
        required_competencies=reqs,
        candidates=cands[:4],
        max_team_size=4,
    )
    impact_none = simulate_absence(snap_no_rep, ["1", "2", "3", "4"], "1")
    assert len(impact_none.replacements) == 1
    assert impact_none.replacements[0].replacement_type == "none"
    assert impact_none.replacements[0].remaining_unsupported == ["Python", "SQL"]


def test_validation_rejects_empty_project_and_unknown_candidate():
    empty_snap = ProjectSnapshot(
        project_id="p:empty",
        project_name="Kosong",
        scenario_id="s:base",
        scenario_name="Base",
        required_competencies=[],
        candidates=[CandidateProfile(id="c:A", code="A", name="A", available=True)],
        max_team_size=4,
    )
    with pytest.raises(ValueError):
        evaluate_competency_support(empty_snap, ["A"])

    valid_snap = ProjectSnapshot(
        project_id="p:ok",
        project_name="OK",
        scenario_id="s:base",
        scenario_name="Base",
        required_competencies=[CompetencyRef(id=PYTHON_URI, name="Python")],
        candidates=[CandidateProfile(id="c:A", code="A", name="A", available=True)],
        max_team_size=4,
    )
    with pytest.raises(ValueError):
        simulate_absence(valid_snap, ["Z"], "Z")


# ---------------------------------------------------------------------------
# 4. Evaluasi Struktur Jaringan Subgraf Tim Aktif (Step 6)
# ---------------------------------------------------------------------------

def test_network_evaluation_uses_active_subgraph_degree_not_global(graph_store):
    snapshot = build_project_snapshot(graph_store, "project:demo", "scenario:baseline")
    metrics_compact = evaluate_team_network(snapshot, ("D", "E"))

    # Subgraf terdiri dari 2 kandidat + 3 kompetensi wajib = 5 node, 4 edge PROVIDES (D->Q, D->R, E->P, E->Q)
    assert metrics_compact.subgraph_node_count == 5
    assert metrics_compact.subgraph_edge_count == 4
    assert metrics_compact.competency_provider_degree == {
        "execute software tests": 1,
        "Python (computer programming)": 1,
        "SQL": 2,
    }
    assert metrics_compact.member_coverage_degree == {"D": 2, "E": 2}
    assert metrics_compact.connected_component_count == 1
    assert metrics_compact.isolated_competencies == []
    assert metrics_compact.isolated_members == []

    # Bandingkan dengan team:gap (A, B) -> execute software tests terisolasi (degree 0)
    metrics_gap = evaluate_team_network(snapshot, ("A", "B"))
    assert metrics_gap.isolated_competencies == ["execute software tests"]
    assert metrics_gap.connected_component_count == 3  # {A, Python}, {B, SQL}, {execute software tests}
    assert metrics_gap.coverage == pytest.approx(2 / 3)


def test_evaluate_all_eight_preset_teams_and_dot_builder(graph_store):
    all_metrics = evaluate_all_preset_teams(graph_store, "scenario:baseline")
    assert len(all_metrics) == 8
    assert all_metrics["team:resilient"].resilience_w == pytest.approx(1.0)
    assert all_metrics["team:single"].resilience_w == pytest.approx(0.0)
    assert all_metrics["team:single"].coverage == pytest.approx(1.0)

    snapshot = build_project_snapshot(graph_store, "project:demo", "scenario:baseline")
    dot = build_subgraph_dot(snapshot, ("D", "E"), absent_code="E", replacement_code="F")
    assert "digraph TeamSubgraph" in dot
    assert "Kandidat E" in dot
    assert "Kandidat F" in dot
