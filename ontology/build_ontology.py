"""Model OWL 2. Setiap pasangan tim dan skenario memiliki konteks tersendiri.
Python hanya menyiapkan objek pemeriksaan. Reasoner menurunkan dukungan.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from owlready2 import (
    AllDifferent,
    AllDisjoint,
    AnnotationProperty,
    DataProperty,
    FunctionalProperty,
    Imp,
    Thing,
    ObjectProperty,
    OneOf,
    get_ontology,
)

from rsbp_team import load_snapshot

IRI = "https://rsbp.example.org/team-resilience#"
OUT = ROOT / "ontology" / "rsbp_team_resilience.owl"


def slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")


def build():
    ds = load_snapshot()
    with (ROOT / "data/clean/skills.csv").open(encoding="utf8", newline="") as f:
        meta = {r["conceptUri"]: r for r in csv.DictReader(f)}
    onto = get_ontology(IRI[:-1])
    with onto:

        class derivedBy(AnnotationProperty):
            pass

        # ---- kelas -------------------------------------------------
        class Concept(Thing):
            pass  # konsep rujukan ESCO

        class Occupation(Concept):
            pass

        class Competency(Concept):
            pass

        class ISCOGroup(Concept):
            pass

        class SkillGroup(Concept):
            pass

        class Candidate(Thing):
            pass

        class AssessmentStatus(Thing):
            pass

        class Assessment(Thing):
            pass

        class Project(Thing):
            pass

        class Team(Thing):
            pass

        class Scenario(Thing):
            pass

        class Availability(Thing):
            pass

        class TeamScenario(Thing):
            pass

        class SupportCheck(Thing):
            pass

        class Support(SupportCheck):
            pass  # objek dukungan turunan

        AllDisjoint(
            [
                Concept,
                Candidate,
                AssessmentStatus,
                Assessment,
                Project,
                Team,
                Scenario,
                Availability,
                TeamScenario,
                SupportCheck,
            ]
        )
        AllDisjoint([Occupation, Competency, ISCOGroup, SkillGroup])

        # ---- properti objek ----------------------------------------
        class requiresCompetency(ObjectProperty):
            domain = [Project]
            range = [Competency]

        class eligibleCandidate(ObjectProperty):
            domain = [Project]
            range = [Candidate]

        class forProject(ObjectProperty, FunctionalProperty):
            domain = [Team]
            range = [Project]

        class hasMember(ObjectProperty):
            domain = [Team]
            range = [Candidate]

        class hasAssessment(ObjectProperty):
            domain = [Candidate]
            range = [Assessment]

        class aboutCompetency(ObjectProperty, FunctionalProperty):
            domain = [Assessment]
            range = [Competency]

        class hasStatus(ObjectProperty, FunctionalProperty):
            domain = [Assessment]
            range = [AssessmentStatus]

        class availabilityOf(ObjectProperty, FunctionalProperty):
            domain = [Availability]
            range = [Candidate]

        class inScenario(ObjectProperty, FunctionalProperty):
            domain = [Availability]
            range = [Scenario]

        # dukungan: relasi biner dari objek Support
        class supportTeam(ObjectProperty, FunctionalProperty):
            domain = [SupportCheck]
            range = [Team]

        class supportRequirement(ObjectProperty, FunctionalProperty):
            domain = [SupportCheck]
            range = [Competency]

        class supportedBy(ObjectProperty, FunctionalProperty):
            domain = [SupportCheck]
            range = [Candidate]

        class supportScenario(ObjectProperty, FunctionalProperty):
            domain = [SupportCheck]
            range = [Scenario]

        class evaluatedTeam(ObjectProperty, FunctionalProperty):
            domain = [TeamScenario]
            range = [Team]

        class activeScenario(ObjectProperty, FunctionalProperty):
            domain = [TeamScenario]
            range = [Scenario]

        class inContext(ObjectProperty, FunctionalProperty):
            domain = [SupportCheck]
            range = [TeamScenario]

        class checksAvailability(ObjectProperty, FunctionalProperty):
            domain = [SupportCheck]
            range = [Availability]

        class broader(ObjectProperty):
            domain = [Concept]
            range = [Concept]

        # relasi turunan oleh SWRL
        class ownsCompetency(ObjectProperty):
            domain = [Candidate]
            range = [Competency]

        class unknownOn(ObjectProperty):
            domain = [Candidate]
            range = [Competency]

        class coversRequirement(ObjectProperty):
            domain = [TeamScenario]
            range = [Competency]

        # ---- properti data -----------------------------------------
        class code(DataProperty, FunctionalProperty):
            domain = [Candidate]
            range = [str]

        class escoUri(DataProperty, FunctionalProperty):
            domain = [Competency]
            range = [str]

        class isAvailable(DataProperty, FunctionalProperty):
            domain = [Availability]
            range = [bool]

        class maxMembers(DataProperty, FunctionalProperty):
            domain = [Project]
            range = [int]

        class modifiedDate(DataProperty, FunctionalProperty):
            domain = [Concept]
            range = [str]

        class skillType(DataProperty, FunctionalProperty):
            domain = [Competency]
            range = [str]

        class iscoGroup(DataProperty, FunctionalProperty):
            domain = [Occupation]
            range = [str]

        class assessmentEvidence(DataProperty, FunctionalProperty):
            domain = [Assessment]
            range = [str]

        class synthetic(DataProperty, FunctionalProperty):
            range = [bool]

        # ---- kelas terdefinisi -------------------------------------
        owned = AssessmentStatus("status_owned")
        developing = AssessmentStatus("status_developing")
        unknown = AssessmentStatus("status_unknown")
        AllDifferent([owned, developing, unknown])
        AssessmentStatus.equivalent_to.append(OneOf([owned, developing, unknown]))

        class OwnedAssessment(Assessment):
            equivalent_to = [Assessment & hasStatus.value(owned)]

        class UnratedAssessment(Assessment):
            equivalent_to = [Assessment & hasStatus.value(unknown)]

        class DevelopingAssessment(Assessment):
            equivalent_to = [Assessment & hasStatus.value(developing)]

        Assessment.is_a.append(hasStatus.exactly(1, AssessmentStatus))
        Assessment.is_a.append(aboutCompetency.exactly(1, Competency))
        Project.is_a.append(requiresCompetency.min(1, Competency))
        Team.is_a.extend([hasMember.min(1, Candidate), hasMember.max(4, Candidate)])
        Team.is_a.append(forProject.exactly(1, Project))

        for cls, props in [
            (TeamScenario, [evaluatedTeam, activeScenario]),
            (Availability, [availabilityOf, inScenario, isAvailable]),
            (
                SupportCheck,
                [
                    supportTeam,
                    supportScenario,
                    supportedBy,
                    supportRequirement,
                    inContext,
                    checksAvailability,
                ],
            ),
        ]:
            for prop in props:
                cls.is_a.append(prop.exactly(1, prop.range[0]))
        # ---- komentar anotasi --------------------------------------
        Support.comment = [
            "Objek dukungan Dukungan(T,p,s,c,z): satu penyedia tersedia dan terkonfirmasi untuk satu kebutuhan."
        ]
        Availability.comment = [
            "Ketersediaan melekat pada skenario sehingga perubahan keadaan tidak mengubah identitas kandidat."
        ]
        Assessment.comment = [
            "Satu pasangan kandidat-kompetensi memiliki satu penilaian aktif; tidak ada penilaian = belum dinilai (open world)."
        ]
        developing.comment = [
            "Perlu pengembangan: bukan penyedia dan bukan 'belum dinilai'."
        ]

        # ---- ABox sintetis -----------------------------------------
        comp_ind = {}
        for uri, name in ds.competencies.items():
            ind = Competency("skill_" + slug(name))
            ind.label = [name]
            ind.escoUri = uri
            ind.modifiedDate = meta[uri]["modifiedDate"]
            if meta[uri]["skillType"]:
                ind.skillType = meta[uri]["skillType"]
            comp_ind[uri] = ind
        cand_ind = {}
        for c, name in ds.candidates.items():
            ind = Candidate("candidate_" + c)
            ind.label = [name]
            ind.code = c
            ind.synthetic = True
            cand_ind[c] = ind
        AllDifferent(list(cand_ind.values()))
        scen_ind = {}
        for sid, name in ds.scenario_names.items():
            ind = Scenario("scenario_" + slug(sid.split(":")[1]))
            ind.label = [name]
            ind.synthetic = True
            scen_ind[sid] = ind
        proj_ind = {}
        for pid, p in ds.projects.items():
            ind = Project("project_" + slug(pid.split(":")[1]))
            ind.label = [p.name]
            ind.maxMembers = 4
            ind.synthetic = True
            ind.requiresCompetency = [comp_ind[s] for s in p.requires]
            ind.eligibleCandidate = [cand_ind[c] for c in p.eligible]
            proj_ind[pid] = ind
        status_ind = {"owned": owned, "developing": developing, "unknown": unknown}
        for (c, s), status in sorted(ds.assessments.items()):
            a = Assessment(f"assessment_{c}_{slug(ds.competencies[s])}")
            a.aboutCompetency = comp_ind[s]
            a.hasStatus = status_ind[status]
            a.synthetic = True
            a.assessmentEvidence = "Synthetic fixture, not a real assessment"
            cand_ind[c].hasAssessment.append(a)
        av = {}
        for sid, absent in ds.scenarios.items():
            for c in ds.candidates:
                v = Availability(f"availability_{c}_{slug(sid.split(':')[1])}")
                v.availabilityOf = cand_ind[c]
                v.inScenario = scen_ind[sid]
                v.isAvailable = c not in absent
                av[sid, c] = v
                v.synthetic = True
        team_ind = {}
        for tid, t in ds.teams.items():
            ind = Team("team_" + slug(tid.split(":")[1]))
            ind.label = [t.name]
            ind.synthetic = True
            ind.forProject = proj_ind[t.project]
            ind.hasMember = [cand_ind[c] for c in t.members]
            team_ind[tid] = ind
        n_checks = 0
        for tid, t in ds.teams.items():
            for sid in ds.scenarios:
                tag = tid.split(":")[1] + "__" + sid.split(":")[1]
                ctx = TeamScenario("case_" + tag)
                ctx.evaluatedTeam = team_ind[tid]
                ctx.activeScenario = scen_ind[sid]
                ctx.synthetic = True
                for c in t.members:
                    for skill in ds.projects[t.project].requires:
                        x = SupportCheck(
                            "check_" + tag + "__" + c + "__" + slug(ds.short(skill))
                        )
                        x.inContext = ctx
                        x.supportTeam = team_ind[tid]
                        x.supportScenario = scen_ind[sid]
                        x.supportRequirement = comp_ind[skill]
                        x.supportedBy = cand_ind[c]
                        x.checksAvailability = av[sid, c]
                        x.synthetic = True
                        n_checks += 1
        SupportCheck.comment = [
            "Hipotesis untuk diuji, hanya anggota kelas Support yang memenuhi R3."
        ]
        coversRequirement.comment = [
            "Cakupan positif untuk satu tim pada satu skenario."
        ]
        # ---- aturan SWRL -------------------------------------------
        r1 = Imp("rule_R1_owns")
        r1.set_as_rule(
            "Candidate(?c), hasAssessment(?c, ?a), aboutCompetency(?a, ?s), "
            "hasStatus(?a, status_owned) -> ownsCompetency(?c, ?s)"
        )
        r2 = Imp("rule_R2_unknown")
        r2.set_as_rule(
            "Candidate(?c), hasAssessment(?c, ?a), aboutCompetency(?a, ?s), "
            "hasStatus(?a, status_unknown) -> unknownOn(?c, ?s)"
        )
        r3 = Imp("rule_R3_support")
        r3.set_as_rule(
            "SupportCheck(?x), supportTeam(?x, ?t), supportedBy(?x, ?c), "
            "supportRequirement(?x, ?s), supportScenario(?x, ?z), "
            "checksAvailability(?x, ?v), availabilityOf(?v, ?c), "
            "inScenario(?v, ?z), isAvailable(?v, true), "
            "hasMember(?t, ?c), ownsCompetency(?c, ?s), forProject(?t, ?p), "
            "requiresCompetency(?p, ?s) -> Support(?x)"
        )
        r4 = Imp("rule_R4_covers")
        r4.set_as_rule(
            "Support(?x), inContext(?x, ?k), supportTeam(?x, ?t), "
            "evaluatedTeam(?k, ?t), supportScenario(?x, ?z), "
            "activeScenario(?k, ?z), supportRequirement(?x, ?s) "
            "-> coversRequirement(?k, ?s)"
        )
    return onto, n_checks


if __name__ == "__main__":
    onto, n = build()
    onto.save(file=str(OUT), format="rdfxml")
    try:
        import rdflib

        g = rdflib.Graph()
        g.parse(str(OUT), format="xml")
        OUT.with_suffix(".ttl").write_text(
            g.serialize(format="turtle").rstrip() + "\n", encoding="utf8"
        )
    except Exception as exc:  # rdflib opsional
        print("Turtle tidak ditulis:", exc)
    print(
        f"Ditulis {OUT} | kelas={len(list(onto.classes()))} individu={len(list(onto.individuals()))} "
        f"checks={n} aturan={len(list(onto.rules()))}"
    )
