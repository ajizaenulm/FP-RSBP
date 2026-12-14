"""Validasi inferensi HermiT pada OWL sumber tanpa menulis fakta turunan ke sumber."""

from pathlib import Path
import sys, csv
from owlready2 import World, sync_reasoner_hermit, OwlReadyInconsistentOntologyError

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from rsbp_team import evaluate, load_snapshot
from rdflib import Graph
from rdflib.compare import isomorphic

owl = root / "ontology/rsbp_team_resilience.owl"


def reason(mutation=None):
    w = World()
    o = w.get_ontology(owl.as_uri()).load()
    with o:
        if mutation:
            mutation(o)
        sync_reasoner_hermit(w, infer_property_values=True, debug=0)
    return o


def main():
    if not isomorphic(
        Graph().parse(owl, format="xml"),
        Graph().parse(owl.with_suffix(".ttl"), format="turtle"),
    ):
        raise RuntimeError("OWL dan Turtle berbeda")
    ds = load_snapshot()
    o = reason()
    print(
        "HermiT konsisten.",
        len(list(o.classes())),
        "kelas,",
        len(list(o.rules())),
        "aturan SWRL",
    )
    assert len(list(o.rules())) == 4
    for status, prop in [("owned", o.ownsCompetency), ("unknown", o.unknownOn)]:
        actual = {(c.code, s.escoUri) for c, s in prop.get_relations()}
        expected = {k for k, v in ds.assessments.items() if v == status}
        assert actual == expected
        print(prop.name, len(actual))
    actual = {
        (s.inContext.name, s.supportRequirement.escoUri, s.supportedBy.code)
        for s in o.Support.instances()
    }
    print("Dukungan R3:", len(actual))
    expected = set()
    rows = []
    for ctx in sorted(o.TeamScenario.instances(), key=lambda c: c.name):
        tid = ctx.evaluatedTeam.name.replace("_", ":", 1)
        sc = ctx.activeScenario.name.replace("_", ":", 1)
        team = ds.teams[tid]
        ev = evaluate(ds, team.project, team.members, sc)
        for req in ev.requirements:
            expected.update((ctx.name, req.skill, c) for c in req.providers)
        skills = {s.escoUri for s in ctx.coversRequirement}
        assert skills == {r.skill for r in ev.requirements if r.supported}, (
            tid,
            sc,
            skills,
        )
        rows.append(
            [
                tid,
                sc,
                len(skills),
                ev.supported,
                ev.required,
                ", ".join(sorted(ds.short(s) for s in skills)),
            ]
        )
    assert (
        len(rows)
        == len({tuple(a[:2]) for a in rows})
        == len(ds.teams) * len(ds.scenarios)
    )
    assert actual == expected, (len(actual), len(expected))
    print("Cakupan R4 sesuai Python:", len(rows), "konteks")
    for row in rows:
        if row[0] in ("team:compact", "team:resilient") and row[1] in (
            "scenario:baseline",
            "scenario:absent_E",
        ):
            print(*row)

    def disjoint(o):
        o.candidate_A.is_a.append(o.Project)

    def functional(o):
        o.assessment_A_SQL.is_a.append(o.hasStatus.value(o.status_unknown))

    for violation in [disjoint, functional]:
        try:
            reason(violation)
        except OwlReadyInconsistentOntologyError:
            print("Pelanggaran terdeteksi:", violation.__name__)
        else:
            raise AssertionError(violation)
    with (root / "docs/ontology.csv").open("w", newline="", encoding="utf8") as f:
        csv.writer(f, lineterminator="\n").writerows(
            [["tim", "skenario", "HermiT", "Python", "wajib", "cakupan OWL"]] + rows
        )


if __name__ == "__main__":
    main()
