"""Kasus acuan (proposal 4.6). Nilai harapan dihitung tangan dari tabel penilaian sintetis:

  Penguasaan 'owned' pada kebutuhan proyek demo (P=Python, Q=SQL, R=execute software tests):
    A:{P} B:{Q} C:{R} D:{Q,R} E:{P,Q} F:{P,R} G:{Q}, R belum dinilai  H:{P} I:{Q} J:{R}
    K:{R}, P belum dinilai  L:{Q,R} M:{P} N:{P,Q,R} O: semua belum dinilai
Jalankan:  python -m pytest -q
"""

from fractions import Fraction as F
from itertools import combinations

import pytest

from rsbp_team import (
    ModelError,
    evaluate,
    explain,
    load_snapshot,
    resilience,
    search_teams,
    simulate_absence,
)
from rsbp_team.model import (
    BACKUP,
    SINGLE,
    SINGLE_UNCERTAIN,
    UNCONFIRMED,
    UNSUPPORTED,
    DEVELOPING,
    OWNED,
    UNKNOWN,
    Dataset,
    Project,
    classify,
)
from rsbp_team.search import candidate_pool, total_combinations, verify_result

DEMO = "project:demo"
OWNS = {
    "A": "P",
    "B": "Q",
    "C": "R",
    "D": "QR",
    "E": "PQ",
    "F": "PR",
    "G": "Q",
    "H": "P",
    "I": "Q",
    "J": "R",
    "K": "R",
    "L": "QR",
    "M": "P",
    "N": "PQR",
}
NAMES = {
    "P": "Python (computer programming)",
    "Q": "SQL",
    "R": "execute software tests",
}


@pytest.fixture(scope="module")
def ds():
    return load_snapshot()


def names(results):
    return {r.name for r in results}


# --- Tabel 3: aturan status dukungan -------------------------------------------------
@pytest.mark.parametrize(
    "h,u,expected",
    [
        (2, 0, BACKUP),
        (3, 2, BACKUP),
        (1, 0, SINGLE),
        (1, 1, SINGLE_UNCERTAIN),
        (0, 0, UNSUPPORTED),
        (0, 3, UNCONFIRMED),
    ],
)
def test_table3_rules(h, u, expected):
    assert classify(h, u) == expected


# --- Kasus acuan pada skenario dasar ------------------------------------------------
def test_01_compact_team_full_coverage(ds):
    ev = evaluate(ds, DEMO, ["D", "E"])
    assert ev.is_full and ev.coverage == 1


def test_02_compact_team_dependencies(ds):
    ev = evaluate(ds, DEMO, ["D", "E"])
    assert names(ev.single_providers) == {NAMES["P"], NAMES["R"]}
    by = {r.name: r for r in ev.requirements}
    assert by[NAMES["Q"]].status == BACKUP and by[NAMES["Q"]].providers == ("D", "E")


def test_03_compact_team_w(ds):
    assert resilience(ds, DEMO, ["D", "E"]).w == F(2, 3)


def test_04_resilient_team_all_backup(ds):
    ev = evaluate(ds, DEMO, ["D", "E", "F"])
    assert all(r.status == BACKUP for r in ev.requirements)
    assert resilience(ds, DEMO, ["D", "E", "F"]).w == 1


def test_05_gap_team_requirement_without_provider(ds):
    ev = evaluate(ds, DEMO, ["A", "B"])
    assert (
        names(ev.unsupported) == {NAMES["R"]}
        and ev.coverage == F(2, 3)
        and not ev.is_full
    )


def test_06_uncertain_team_unconfirmed(ds):
    ev = evaluate(ds, DEMO, ["A", "G"])
    assert names(ev.unconfirmed) == {NAMES["R"]} and ev.coverage == F(2, 3)


def test_07_all_unknown_team(ds):
    ev = evaluate(ds, DEMO, ["O"])
    assert ev.coverage == 0 and len(ev.unconfirmed) == 3


def test_08_single_candidate_covers_all_but_w_zero(ds):
    ev, rs = evaluate(ds, DEMO, ["N"]), resilience(ds, DEMO, ["N"])
    assert ev.is_full and rs.w == 0 and len(ev.single_providers) == 3


def test_09_developing_is_not_provider_nor_unknown(ds):
    ev = evaluate(
        ds, DEMO, ["H"]
    )  # H hanya menguasai Python; Q dan R berstatus developing
    by = {r.name: r for r in ev.requirements}
    assert by[NAMES["Q"]].status == UNSUPPORTED and by[NAMES["Q"]].unknown == ()


def test_10_missing_assessment_is_unknown():
    ds = Dataset({"X": "X"}, {"s": "S"}, {}, {"p": Project("p", "P", ("s",), ("X",))})
    ev = evaluate(ds, "p", ["X"])
    assert ev.requirements[0].status == UNCONFIRMED and ds.status("X", "s") == UNKNOWN


def test_11_duplicate_member_counted_once(ds):
    ev = evaluate(ds, DEMO, ["D", "D", "E"])
    assert ev.members == ("D", "E") and len(ev.requirements[0].providers) <= 2


def test_12_two_providers_same_skill_not_double_counted_by_path(ds):
    ev = evaluate(ds, DEMO, ["D", "E"])
    q = next(r for r in ev.requirements if r.name == "SQL")
    assert len(set(q.providers)) == len(q.providers) == 2


# --- Ketidakhadiran ------------------------------------------------------------------
def test_13_absent_E_in_compact_loses_python(ds):
    ev = evaluate(ds, DEMO, ["D", "E"], "scenario:absent_E")
    assert ev.coverage == F(2, 3) and names(ev.unsupported) == {NAMES["P"]}


def test_14_absent_D_in_compact_loses_tests(ds):
    ev = evaluate(ds, DEMO, ["D", "E"], "scenario:absent_D")
    assert names(ev.unsupported) == {NAMES["R"]}


def test_15_absent_in_resilient_team_keeps_full_coverage(ds):
    for m in "DEF":
        assert evaluate(ds, DEMO, ["D", "E", "F"], f"scenario:absent_{m}").is_full


def test_16_absent_non_member_changes_nothing(ds):
    assert evaluate(ds, DEMO, ["D", "E"], "scenario:absent_A").coverage == 1


def test_17_full_replacements_for_python(ds):
    rep = simulate_absence(ds, DEMO, ["D", "E"], "E")
    assert names(rep.lost) == {NAMES["P"]}
    assert {r.candidate for r in rep.full_replacements} == {"A", "F", "H", "M", "N"}
    assert rep.partial_replacements == ()


def test_18_replacements_for_tests_skill(ds):
    rep = simulate_absence(ds, DEMO, ["D", "E"], "D")
    assert {r.candidate for r in rep.full_replacements} == {
        "C",
        "F",
        "J",
        "K",
        "L",
        "N",
    }


def test_19_unavailable_candidates_are_not_replacements(ds):
    rep = simulate_absence(ds, DEMO, ["D", "E"], "E", scenario="scenario:absent_N")
    assert "N" not in {r.candidate for r in rep.full_replacements}


def test_20_partial_and_full_replacement_when_two_lost(ds):
    rep = simulate_absence(ds, DEMO, ["D"], "D")
    assert names(rep.lost) == {NAMES["Q"], NAMES["R"]}
    assert {r.candidate for r in rep.full_replacements} == {"L", "N"}
    b = next(r for r in rep.partial_replacements if r.candidate == "B")
    assert b.recovered == ("SQL",) and b.remaining == ("execute software tests",)


def test_21_no_single_replacement_possible():
    ds = Dataset(
        {"X": "X", "Y": "Y", "Z": "Z"},
        {"s1": "S1", "s2": "S2"},
        {
            ("X", "s1"): OWNED,
            ("X", "s2"): OWNED,
            ("Y", "s1"): OWNED,
            ("Z", "s2"): OWNED,
        },
        {"p": Project("p", "P", ("s1", "s2"), ("X", "Y", "Z"))},
    )
    rep = simulate_absence(ds, "p", ["X"], "X")
    assert not rep.full_replacements and rep.no_single_replacement
    assert {r.candidate for r in rep.partial_replacements} == {"Y", "Z"}


def test_22_no_loss_no_replacement(ds):
    rep = simulate_absence(ds, DEMO, ["D", "E", "F"], "D")
    assert rep.lost == () and "tidak diperlukan" in rep.note


def test_23_absent_must_be_member(ds):
    with pytest.raises(ModelError):
        simulate_absence(ds, DEMO, ["D", "E"], "A")


# --- Pencarian komposisi --------------------------------------------------------------
def brute_force(ds, project, pool, k):
    """Implementasi independen berbasis himpunan Python (bukan bitmask)."""
    req = ds.project(project).requires
    out = []
    for size in range(1, k + 1):
        for team in combinations(pool, size):

            def cov(members):
                return F(
                    sum(any(ds.status(c, s) == OWNED for c in members) for s in req),
                    len(req),
                )

            w = (
                F(0)
                if size == 1
                else min(cov([x for x in team if x != m]) for m in team)
            )
            out.append((team, cov(team), w))
    return out


def test_24_total_combinations_is_1940():
    assert total_combinations(15, 4) == 1940 == 15 + 105 + 455 + 1365


def test_25_search_examines_all_combinations(ds):
    assert search_teams(ds, DEMO, max_members=4).examined == 1940


def test_26_search_matches_independent_bruteforce(ds):
    pool = candidate_pool(ds, DEMO)
    bf = {t: (c, w) for t, c, w in brute_force(ds, DEMO, pool, 4)}
    rep = search_teams(ds, DEMO, max_members=4, top_n=10_000, require_full=False)
    assert len(rep.results) == 1940
    for r in rep.results:
        assert bf[r.members] == (r.coverage, r.w)
    assert rep.full_coverage == sum(1 for c, _ in bf.values() if c == 1)


def test_27_fast_path_matches_reference_model_for_all_teams(ds):
    rep = search_teams(ds, DEMO, max_members=4, top_n=10_000, require_full=False)
    for r in rep.results:
        verify_result(ds, DEMO, r)


def test_28_compact_picks_fewest_members(ds):
    rep = search_teams(ds, DEMO, mode="compact")
    assert rep.best.members == ("N",) and rep.best.w == 0


def test_29_compact_without_N_picks_two_members(ds):
    rep = search_teams(ds, DEMO, "scenario:absent_N", mode="compact")
    assert rep.best.size == 2 and rep.best.w == F(2, 3)


def test_30_resilient_prefers_highest_w_then_size(ds):
    rep = search_teams(ds, DEMO, mode="resilient")
    assert rep.best.w == 1 and rep.best.size == 3
    pool = candidate_pool(ds, DEMO)
    assert not any(
        c == 1 and w == 1 and len(t) <= 2 for t, c, w in brute_force(ds, DEMO, pool, 2)
    )
    expected_ties = (
        sum(
            1
            for t, c, w in brute_force(ds, DEMO, pool, 3)
            if c == 1 and w == 1 and len(t) == 3
        )
        - 1
    )
    assert rep.tied_with_best == expected_ties


def test_31_impossible_requirements_within_limit(ds):
    # automation butuh 4 kompetensi; tidak ada kandidat tunggal yang menguasai semuanya
    rep = search_teams(ds, "project:automation", max_members=1)
    assert rep.results == () and rep.full_coverage == 0


def test_32_scenario_changes_pool_not_identity(ds):
    assert "E" not in candidate_pool(ds, DEMO, "scenario:absent_E")
    assert "E" in candidate_pool(ds, DEMO)


# --- Validasi masukan -----------------------------------------------------------------
def test_33_empty_requirements_rejected():
    ds = Dataset({"X": "X"}, {}, {}, {"p": Project("p", "P", (), ("X",))})
    with pytest.raises(ModelError):
        evaluate(ds, "p", ["X"])


def test_34_unknown_candidate_rejected(ds):
    with pytest.raises(ModelError):
        evaluate(ds, DEMO, ["Z9"])


@pytest.mark.parametrize("bad", [0, 5, -1])
def test_35_invalid_member_limit_rejected(ds, bad):
    with pytest.raises(ModelError):
        search_teams(ds, DEMO, max_members=bad)


def test_36_unknown_scenario_and_project_rejected(ds):
    with pytest.raises(ModelError):
        evaluate(ds, DEMO, ["D"], "scenario:nope")
    with pytest.raises(ModelError):
        evaluate(ds, "project:nope", ["D"])


def test_37_more_than_15_candidates_rejected(ds):
    with pytest.raises(ModelError):
        search_teams(ds, DEMO, pool=tuple(f"c{i}" for i in range(16)))


def test_38_invalid_status_rejected():
    with pytest.raises(ModelError):
        Dataset({"X": "X"}, {"s": "S"}, {("X", "s"): "expert"}, {})


# --- Penjelasan dan kebenaran data ----------------------------------------------------
def test_39_explanation_names_providers_and_caveat(ds):
    text = "\n".join(explain(ds, evaluate(ds, DEMO, ["A", "G"])))
    assert "H=1" in text and "U=1" in text and "kapasitas waktu" in text


def test_40_example_teams_in_snapshot_match_proposal(ds):
    assert ds.teams["team:compact"].members == ("D", "E")
    assert ds.teams["team:resilient"].members == ("D", "E", "F")
    assert evaluate(
        ds, "project:data_model", list(ds.teams["team:data_model"].members)
    ).is_full
    assert evaluate(
        ds, "project:automation", list(ds.teams["team:extended"].members)
    ).is_full
