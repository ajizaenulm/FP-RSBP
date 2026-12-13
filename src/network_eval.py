"""Step 1, Step 3 & Step 6 — Parser Cypher lokal, integrasi Neo4j 5.26, ekspor data sintetis,
cek integritas graf, dan evaluasi struktur jaringan Knowledge Graph.

Branch : dev/aji
Owner  : Aji Zaenul Musthofa (5025241065)
Acuan  : Proposal Bab 3.3 & 4.6, RSBP_ALL_IN_ONE.cypher (1.879 node, 10.769 relasi)
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import networkx as nx
from dotenv import load_dotenv

from src.schemas import AssessmentStatus, CandidateProfile, CompetencyRef, ProjectSnapshot
from src.simulation import evaluate_team

DEFAULT_CYPHER_PATH = Path(__file__).resolve().parent.parent / "RSBP_ALL_IN_ONE.cypher"
EXPECTED_TOTAL_NODES = 1879
EXPECTED_TOTAL_RELATIONSHIPS = 10769
VALID_ASSESSMENT_STATUSES = {"owned", "developing", "unknown"}


@dataclass
class GraphEdge:
    """Satu relasi berarah pada Knowledge Graph."""

    rel_type: str
    start_id: str
    end_id: str
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphStore:
    """Representasi graf di memori hasil parse `RSBP_ALL_IN_ONE.cypher`."""

    nodes: dict[str, dict[str, Any]] = field(default_factory=dict)
    node_labels: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    edges: list[GraphEdge] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    indexes: list[str] = field(default_factory=list)

    def nodes_with_label(self, label: str) -> dict[str, dict[str, Any]]:
        return {
            node_id: props
            for node_id, props in self.nodes.items()
            if label in self.node_labels[node_id]
        }

    def edges_of_type(self, rel_type: str) -> list[GraphEdge]:
        return [edge for edge in self.edges if edge.rel_type == rel_type]


@dataclass(frozen=True)
class TeamNetworkMetrics:
    """Hasil evaluasi struktur jaringan pada subgraf tim & kebutuhan aktif (Bab 4.6)."""

    project_id: str
    scenario_id: str
    team_members: tuple[str, ...]
    subgraph_node_count: int
    subgraph_edge_count: int
    competency_provider_degree: dict[str, int]
    member_coverage_degree: dict[str, int]
    connected_components: list[list[str]]
    connected_component_count: int
    isolated_competencies: list[str]
    isolated_members: list[str]
    coverage: float
    single_provider_count: int
    unconfirmed_count: int
    unsupported_count: int
    resilience_w: float


def _cypher_list_to_json(literal: str) -> list[dict[str, Any]]:
    """Konversi aman literal list map Cypher (`UNWIND [...] AS row`) menjadi list dict Python.

    Hanya memberi tanda kutip pada nama key map yang berada di luar string bertanda kutip.
    """
    out: list[str] = []
    i = 0
    n = len(literal)
    in_string = False

    while i < n:
        ch = literal[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(literal[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue

        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue

        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (literal[j].isalnum() or literal[j] == "_"):
                j += 1
            token = literal[i:j]
            k = j
            while k < n and literal[k].isspace():
                k += 1
            if k < n and literal[k] == ":":
                out.append(f'"{token}"')
            else:
                out.append(token)
            i = j
            continue

        out.append(ch)
        i += 1

    parsed = json.loads("".join(out))
    if not isinstance(parsed, list):
        raise ValueError("Blok UNWIND tidak menghasilkan list.")
    return parsed


def _split_cypher_statements(text: str) -> list[str]:
    """Pisahkan statement Cypher berdasarkan `;` di luar string literal dan komentar `//`."""
    statements: list[str] = []
    buf: list[str] = []
    i = 0
    n = len(text)
    in_double = False
    in_single = False

    while i < n:
        ch = text[i]
        if in_double:
            buf.append(ch)
            if ch == "\\" and i + 1 < n:
                buf.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_double = False
            i += 1
            continue

        if in_single:
            buf.append(ch)
            if ch == "\\" and i + 1 < n:
                buf.append(text[i + 1])
                i += 2
                continue
            if ch == "'":
                in_single = False
            i += 1
            continue

        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue

        if ch == '"':
            in_double = True
            buf.append(ch)
            i += 1
            continue

        if ch == "'":
            in_single = True
            buf.append(ch)
            i += 1
            continue

        if ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += 1
            continue

        buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def load_graph_from_cypher(cypher_path: Path | str = DEFAULT_CYPHER_PATH) -> GraphStore:
    """Parse seluruh node, relasi, constraint, dan index dari `RSBP_ALL_IN_ONE.cypher`."""
    path = Path(cypher_path)
    text = path.read_text(encoding="utf-8")
    store = GraphStore()

    for clean_stmt in _split_cypher_statements(text):
        if clean_stmt.startswith("CREATE CONSTRAINT"):
            store.constraints.append(clean_stmt)
            continue
        if clean_stmt.startswith("CREATE INDEX"):
            store.indexes.append(clean_stmt)
            continue
        if not clean_stmt.startswith("UNWIND ["):
            continue

        unwind_match = re.search(r"UNWIND\s+(\[.*\])\s+AS\s+row", clean_stmt, flags=re.DOTALL)
        if not unwind_match:
            continue
        rows = _cypher_list_to_json(unwind_match.group(1))

        if "MERGE (n:Entity {id: row.id})" in clean_stmt:
            label_match = re.search(r"SET\s+n((?::[A-Za-z_][A-Za-z0-9_]*)+)", clean_stmt)
            extra_labels = (
                [lbl for lbl in label_match.group(1).split(":") if lbl] if label_match else []
            )
            for row in rows:
                node_id = row["id"]
                props = dict(row.get("properties", {}))
                props["id"] = node_id
                store.nodes.setdefault(node_id, {}).update(props)
                store.node_labels[node_id].add("Entity")
                store.node_labels[node_id].update(extra_labels)
        else:
            rel_match = re.search(r"MERGE\s+\(a\)-\[r:([A-Z0-9_]+)\]->\(b\)", clean_stmt)
            if not rel_match:
                continue
            rel_type = rel_match.group(1)
            for row in rows:
                store.edges.append(
                    GraphEdge(
                        rel_type=rel_type,
                        start_id=row["start"],
                        end_id=row["end"],
                        properties=dict(row.get("properties", {})),
                    )
                )

    return store


def summarize_graph_topology(store: GraphStore) -> dict[str, Any]:
    """Laporkan jumlah node per label dan jumlah relasi per tipe pada Knowledge Graph."""
    label_counts: Counter[str] = Counter()
    for labels in store.node_labels.values():
        for lbl in labels:
            if lbl not in {"Entity", "Concept"}:
                label_counts[lbl] += 1

    rel_counts: Counter[str] = Counter(edge.rel_type for edge in store.edges)
    return {
        "total_nodes": len(store.nodes),
        "total_relationships": len(store.edges),
        "constraints": len(store.constraints),
        "indexes": len(store.indexes),
        "nodes_by_label": dict(sorted(label_counts.items())),
        "relationships_by_type": dict(sorted(rel_counts.items())),
    }


def verify_integrity(store: GraphStore) -> dict[str, int]:
    """Jalankan seluruh 9 pemeriksaan integritas Blok 64 `RSBP_ALL_IN_ONE.cypher`.

    Setiap entri harus bernilai 0 agar kriteria integritas data terpenuhi.
    """
    assessments = store.nodes_with_label("Assessment")
    candidates = store.nodes_with_label("Candidate")
    scenarios = store.nodes_with_label("Scenario")
    teams = store.nodes_with_label("Team")

    has_assessment_by_target: Counter[str] = Counter()
    cand_of_assessment: dict[str, str] = {}
    for e in store.edges_of_type("HAS_ASSESSMENT"):
        has_assessment_by_target[e.end_id] += 1
        cand_of_assessment[e.end_id] = e.start_id

    about_comp_by_source: Counter[str] = Counter()
    comp_of_assessment: dict[str, str] = {}
    for e in store.edges_of_type("ABOUT_COMPETENCY"):
        about_comp_by_source[e.start_id] += 1
        comp_of_assessment[e.start_id] = e.end_id

    invalid_assessment_status = sum(
        1 for props in assessments.values() if props.get("status") not in VALID_ASSESSMENT_STATUSES
    )
    invalid_assessment_arity = sum(
        1
        for aid in assessments
        if has_assessment_by_target[aid] != 1 or about_comp_by_source[aid] != 1
    )

    pair_counts: Counter[tuple[str, str]] = Counter()
    for aid in assessments:
        if aid in cand_of_assessment and aid in comp_of_assessment:
            pair_counts[(cand_of_assessment[aid], comp_of_assessment[aid])] += 1
    duplicate_candidate_assessment = sum(1 for cnt in pair_counts.values() if cnt != 1)

    for_project_edges = store.edges_of_type("FOR_PROJECT")
    team_project_counts: Counter[str] = Counter(e.start_id for e in for_project_edges)
    team_to_project = {e.start_id: e.end_id for e in for_project_edges}
    invalid_team_project_count = sum(1 for tid in teams if team_project_counts[tid] != 1)

    project_reqs: defaultdict[str, set[str]] = defaultdict(set)
    for e in store.edges_of_type("REQUIRES_COMPETENCY"):
        if "Project" in store.node_labels[e.start_id]:
            project_reqs[e.start_id].add(e.end_id)
    empty_project_requirements = sum(
        1 for tid, pid in team_to_project.items() if not project_reqs[pid]
    )

    team_members: defaultdict[str, set[str]] = defaultdict(set)
    for e in store.edges_of_type("HAS_MEMBER"):
        team_members[e.start_id].add(e.end_id)
    empty_team = sum(1 for tid in teams if not team_members[tid])

    eligible_by_project: defaultdict[str, set[str]] = defaultdict(set)
    for e in store.edges_of_type("ELIGIBLE_CANDIDATE"):
        eligible_by_project[e.start_id].add(e.end_id)
    ineligible_team_member = sum(
        1
        for tid, members in team_members.items()
        for cid in members
        if cid not in eligible_by_project[team_to_project.get(tid, "")]
    )

    avail_edges: defaultdict[tuple[str, str], list[Any]] = defaultdict(list)
    for e in store.edges_of_type("AVAILABLE_IN"):
        avail_edges[(e.start_id, e.end_id)].append(e.properties.get("available"))
    missing_or_duplicate_availability = sum(
        1
        for cid in candidates
        for sid in scenarios
        if len(avail_edges[(cid, sid)]) != 1 or not isinstance(avail_edges[(cid, sid)][0], bool)
    )

    unlabelled_synthetic_assessment = sum(
        1 for props in assessments.values() if props.get("synthetic") is not True
    )

    return {
        "invalid_assessment_status": invalid_assessment_status,
        "invalid_assessment_arity": invalid_assessment_arity,
        "duplicate_candidate_assessment": duplicate_candidate_assessment,
        "invalid_team_project_count": invalid_team_project_count,
        "empty_project_requirements": empty_project_requirements,
        "empty_team": empty_team,
        "ineligible_team_member": ineligible_team_member,
        "missing_or_duplicate_availability": missing_or_duplicate_availability,
        "unlabelled_synthetic_assessment": unlabelled_synthetic_assessment,
    }


def get_team_info(store: GraphStore, team_id: str) -> tuple[str, tuple[str, ...]]:
    """Ambil `(project_id, tuple_kode_anggota)` untuk satu node Team."""
    if team_id not in store.nodes or "Team" not in store.node_labels[team_id]:
        raise ValueError(f"Tim tidak ditemukan: {team_id!r}.")

    project_ids = [e.end_id for e in store.edges_of_type("FOR_PROJECT") if e.start_id == team_id]
    if len(project_ids) != 1:
        raise ValueError(f"Tim {team_id!r} harus terhubung ke tepat satu proyek.")

    member_codes = sorted(
        store.nodes[e.end_id]["code"]
        for e in store.edges_of_type("HAS_MEMBER")
        if e.start_id == team_id
    )
    return project_ids[0], tuple(member_codes)


def build_project_snapshot(
    store: GraphStore,
    project_id: str,
    scenario_id: str = "scenario:baseline",
    max_team_size: int = 4,
) -> ProjectSnapshot:
    """Bangun `ProjectSnapshot` dari GraphStore lokal untuk satu proyek & satu skenario."""
    if project_id not in store.nodes or "Project" not in store.node_labels[project_id]:
        raise ValueError(f"Proyek tidak ditemukan: {project_id!r}.")
    if scenario_id not in store.nodes or "Scenario" not in store.node_labels[scenario_id]:
        raise ValueError(f"Skenario tidak ditemukan: {scenario_id!r}.")

    req_ids = [
        e.end_id for e in store.edges_of_type("REQUIRES_COMPETENCY") if e.start_id == project_id
    ]
    required_competencies = sorted(
        [
            CompetencyRef(
                id=cid,
                name=store.nodes[cid]["name"],
                skill_type=store.nodes[cid].get("skillType", ""),
                direct_ict=bool(store.nodes[cid].get("directICT", True)),
            )
            for cid in req_ids
        ],
        key=lambda c: c.name.lower(),
    )

    avail_map: dict[str, bool] = {}
    for e in store.edges_of_type("AVAILABLE_IN"):
        if e.end_id == scenario_id:
            avail_map[e.start_id] = bool(e.properties["available"])

    comp_of_assessment = {e.start_id: e.end_id for e in store.edges_of_type("ABOUT_COMPETENCY")}
    assessments_by_cand: defaultdict[str, dict[str, AssessmentStatus]] = defaultdict(dict)
    for e in store.edges_of_type("HAS_ASSESSMENT"):
        aid = e.end_id
        comp_id = comp_of_assessment[aid]
        status: AssessmentStatus = store.nodes[aid]["status"]
        assessments_by_cand[e.start_id][comp_id] = status

    eligible_ids = [
        e.end_id for e in store.edges_of_type("ELIGIBLE_CANDIDATE") if e.start_id == project_id
    ]
    candidates = sorted(
        [
            CandidateProfile(
                id=cid,
                code=store.nodes[cid]["code"],
                name=store.nodes[cid]["name"],
                available=avail_map[cid],
                assessments=dict(assessments_by_cand[cid]),
                synthetic=bool(store.nodes[cid].get("synthetic", True)),
            )
            for cid in eligible_ids
        ],
        key=lambda c: c.code,
    )

    return ProjectSnapshot(
        project_id=project_id,
        project_name=store.nodes[project_id]["name"],
        scenario_id=scenario_id,
        scenario_name=store.nodes[scenario_id]["name"],
        required_competencies=required_competencies,
        candidates=candidates,
        max_team_size=max_team_size,
    )


def build_team_bipartite_graph(
    snapshot: ProjectSnapshot,
    team_members: tuple[str, ...] | list[str],
    excluded_codes: set[str] | None = None,
) -> nx.Graph:
    """Bangun subgraf bipartit (Anggota Tim <-> Kompetensi Wajib Proyek) pada skenario aktif.

    Edge hanya dibuat jika anggota tersedia dan memiliki status penilaian `'owned'` pada
    kompetensi wajib tersebut. Degree global katalog ESCO tidak dicampurkan ke sini.
    """
    excluded = excluded_codes or set()
    cand_by_code = {c.code: c for c in snapshot.candidates}

    graph = nx.Graph()
    for comp in snapshot.required_competencies:
        graph.add_node(
            comp.name,
            node_kind="Competency",
            entity_id=comp.id,
        )

    for code in sorted(set(team_members)):
        cand = cand_by_code[code]
        is_active = cand.available and code not in excluded
        node_label = f"Kandidat {code}"
        graph.add_node(
            node_label,
            node_kind="Candidate",
            entity_id=cand.id,
            code=code,
            available=is_active,
        )
        if not is_active:
            continue
        for comp in snapshot.required_competencies:
            if cand.assessments.get(comp.id) == "owned":
                graph.add_edge(node_label, comp.name, relation="PROVIDES")

    return graph


def evaluate_team_network(
    snapshot: ProjectSnapshot,
    team_members: tuple[str, ...] | list[str],
) -> TeamNetworkMetrics:
    """Hitung metrik evaluasi jaringan & relevansi keputusan pada subgraf tim aktif (Bab 4.6)."""
    team_eval = evaluate_team(snapshot, team_members)
    bipartite = build_team_bipartite_graph(snapshot, team_eval.members)

    comp_degrees = {
        comp.name: int(bipartite.degree[comp.name])
        for comp in sorted(snapshot.required_competencies, key=lambda c: c.name.lower())
    }
    member_degrees = {
        code: int(bipartite.degree[f"Kandidat {code}"])
        for code in sorted(team_eval.members)
    }

    components = sorted(
        [sorted(list(comp)) for comp in nx.connected_components(bipartite)],
        key=lambda grp: (-len(grp), grp[0]),
    )
    isolated_competencies = sorted([name for name, deg in comp_degrees.items() if deg == 0])
    isolated_members = sorted([code for code, deg in member_degrees.items() if deg == 0])

    return TeamNetworkMetrics(
        project_id=snapshot.project_id,
        scenario_id=snapshot.scenario_id,
        team_members=team_eval.members,
        subgraph_node_count=bipartite.number_of_nodes(),
        subgraph_edge_count=bipartite.number_of_edges(),
        competency_provider_degree=comp_degrees,
        member_coverage_degree=member_degrees,
        connected_components=components,
        connected_component_count=len(components),
        isolated_competencies=isolated_competencies,
        isolated_members=isolated_members,
        coverage=team_eval.coverage,
        single_provider_count=team_eval.single_provider_count,
        unconfirmed_count=team_eval.unconfirmed_count,
        unsupported_count=team_eval.unsupported_count,
        resilience_w=team_eval.resilience_w,
    )


def evaluate_all_preset_teams(
    store: GraphStore,
    scenario_id: str = "scenario:baseline",
) -> dict[str, TeamNetworkMetrics]:
    """Jalankan evaluasi jaringan untuk seluruh 8 tim preset pada satu skenario."""
    results: dict[str, TeamNetworkMetrics] = {}
    for team_id in sorted(store.nodes_with_label("Team")):
        project_id, members = get_team_info(store, team_id)
        snapshot = build_project_snapshot(store, project_id, scenario_id=scenario_id)
        results[team_id] = evaluate_team_network(snapshot, members)
    return results


def export_synthetic_dataset(
    cypher_path: Path | str = DEFAULT_CYPHER_PATH,
    output_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Step 1 — Ekstrak & pisahkan seluruh data sintetis dari `RSBP_ALL_IN_ONE.cypher` ke CSV & JSON."""
    store = load_graph_from_cypher(cypher_path)
    out_path = Path(output_dir) if output_dir else Path(cypher_path).parent / "data" / "synthetic"
    out_path.mkdir(parents=True, exist_ok=True)

    # 1. Candidates (15)
    candidates_rows = [
        {
            "candidate_id": cid,
            "code": props["code"],
            "name": props["name"],
            "synthetic": props["synthetic"],
        }
        for cid, props in sorted(store.nodes_with_label("Candidate").items())
    ]

    # 2. Assessments (75) — gabungkan candidate_id & competency_uri agar self-contained
    cand_of_a = {e.end_id: e.start_id for e in store.edges_of_type("HAS_ASSESSMENT")}
    comp_of_a = {e.start_id: e.end_id for e in store.edges_of_type("ABOUT_COMPETENCY")}
    assessments_rows = [
        {
            "assessment_id": aid,
            "candidate_id": cand_of_a[aid],
            "candidate_code": store.nodes[cand_of_a[aid]]["code"],
            "competency_uri": comp_of_a[aid],
            "competency_name": store.nodes[comp_of_a[aid]]["name"],
            "label": props["name"],
            "status": props["status"],
            "evidence": props["evidence"],
            "synthetic": props["synthetic"],
        }
        for aid, props in sorted(store.nodes_with_label("Assessment").items())
    ]

    # 3. Projects (3) & Project Requirements (11)
    projects_rows = [
        {
            "project_id": pid,
            "name": props["name"],
            "synthetic": props["synthetic"],
        }
        for pid, props in sorted(store.nodes_with_label("Project").items())
    ]
    project_req_rows = sorted(
        [
            {
                "project_id": e.start_id,
                "competency_uri": e.end_id,
                "competency_name": store.nodes[e.end_id]["name"],
                "importance": e.properties.get("importance", "required"),
                "source": e.properties.get("source", ""),
            }
            for e in store.edges_of_type("REQUIRES_COMPETENCY")
            if "Project" in store.node_labels[e.start_id]
        ],
        key=lambda r: (r["project_id"], r["competency_uri"]),
    )

    # 4. Teams (8) & Team Members (17)
    team_to_proj = {e.start_id: e.end_id for e in store.edges_of_type("FOR_PROJECT")}
    teams_rows = [
        {
            "team_id": tid,
            "name": props["name"],
            "project_id": team_to_proj[tid],
            "origin": props.get("origin", ""),
            "synthetic": props["synthetic"],
        }
        for tid, props in sorted(store.nodes_with_label("Team").items())
    ]
    team_members_rows = sorted(
        [
            {
                "team_id": e.start_id,
                "candidate_id": e.end_id,
                "candidate_code": store.nodes[e.end_id]["code"],
            }
            for e in store.edges_of_type("HAS_MEMBER")
        ],
        key=lambda r: (r["team_id"], r["candidate_code"]),
    )

    # 5. Scenarios (16) & Availability (240)
    scenarios_rows = [
        {
            "scenario_id": sid,
            "name": props["name"],
            "absent_code": props.get("absentCode", ""),
            "synthetic": props["synthetic"],
        }
        for sid, props in sorted(store.nodes_with_label("Scenario").items())
    ]
    availability_rows = sorted(
        [
            {
                "candidate_id": e.start_id,
                "candidate_code": store.nodes[e.start_id]["code"],
                "scenario_id": e.end_id,
                "available": e.properties["available"],
            }
            for e in store.edges_of_type("AVAILABLE_IN")
        ],
        key=lambda r: (r["scenario_id"], r["candidate_code"]),
    )

    csv_exports: dict[str, list[dict[str, Any]]] = {
        "candidates.csv": candidates_rows,
        "assessments.csv": assessments_rows,
        "projects.csv": projects_rows,
        "project_requirements.csv": project_req_rows,
        "teams.csv": teams_rows,
        "team_members.csv": team_members_rows,
        "scenarios.csv": scenarios_rows,
        "availability.csv": availability_rows,
    }

    written_files: dict[str, dict[str, Any]] = {}
    for filename, rows in csv_exports.items():
        file_path = out_path / filename
        fieldnames = list(rows[0].keys()) if rows else []
        with file_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        written_files[filename] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(file_path.read_bytes()).hexdigest(),
        }

    cypher_sha256 = hashlib.sha256(Path(cypher_path).read_bytes()).hexdigest()
    manifest = {
        "source_file": Path(cypher_path).name,
        "source_sha256": cypher_sha256,
        "synthetic_disclaimer": (
            "Seluruh profil kandidat, penilaian, proyek, tim, dan ketersediaan skenario "
            "merupakan data sintetis untuk evaluasi model dan bukan hasil observasi individu nyata."
        ),
        "esco_reference_dataset": store.nodes.get("dataset:esco:1.2.1:en", {}),
        "integrity_checks": verify_integrity(store),
        "files": written_files,
    }
    manifest_path = out_path / "synthetic_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


# ---------------------------------------------------------------------------
# Integrasi Neo4j 5.26 Langsung (aktif jika Neo4j & .env tersedia)
# ---------------------------------------------------------------------------

def _get_neo4j_credentials() -> tuple[str, str, str, str]:
    load_dotenv()
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "")
    database = os.getenv("NEO4J_DATABASE", "neo4j")
    return uri, user, password, database


def fetch_graph_summary_from_neo4j(
    uri: str | None = None,
    user: str | None = None,
    password: str | None = None,
    database: str | None = None,
) -> dict[str, Any]:
    """Ambil ringkasan jumlah node per label dan relasi per tipe langsung dari Neo4j 5.26."""
    from neo4j import GraphDatabase

    env_uri, env_user, env_pw, env_db = _get_neo4j_credentials()
    driver = GraphDatabase.driver(uri or env_uri, auth=(user or env_user, password or env_pw))
    db = database or env_db
    try:
        with driver.session(database=db) as session:
            total_nodes = session.run("MATCH (n:Entity) RETURN count(n) AS c").single()["c"]
            total_rels = session.run(
                "MATCH (:Entity)-[r]->(:Entity) RETURN count(r) AS c"
            ).single()["c"]
            node_rows = session.run(
                """
                MATCH (n:Entity)
                UNWIND labels(n) AS lbl
                WITH lbl WHERE NOT lbl IN ['Entity', 'Concept']
                RETURN lbl AS label, count(*) AS cnt
                ORDER BY label
                """
            ).data()
            rel_rows = session.run(
                """
                MATCH (:Entity)-[r]->(:Entity)
                RETURN type(r) AS relType, count(r) AS cnt
                ORDER BY relType
                """
            ).data()
        return {
            "total_nodes": total_nodes,
            "total_relationships": total_rels,
            "nodes_by_label": {r["label"]: r["cnt"] for r in node_rows},
            "relationships_by_type": {r["relType"]: r["cnt"] for r in rel_rows},
        }
    finally:
        driver.close()


def fetch_project_snapshot_from_neo4j(
    project_id: str,
    scenario_id: str = "scenario:baseline",
    max_team_size: int = 4,
    uri: str | None = None,
    user: str | None = None,
    password: str | None = None,
    database: str | None = None,
) -> ProjectSnapshot:
    """Ambil `ProjectSnapshot` langsung dari Neo4j 5.26 untuk satu proyek dan satu skenario."""
    from neo4j import GraphDatabase

    env_uri, env_user, env_pw, env_db = _get_neo4j_credentials()
    driver = GraphDatabase.driver(uri or env_uri, auth=(user or env_user, password or env_pw))
    db = database or env_db
    try:
        with driver.session(database=db) as session:
            meta = session.run(
                """
                MATCH (p:Project {id: $projectId}), (sc:Scenario {id: $scenarioId})
                RETURN p.name AS projectName, sc.name AS scenarioName
                """,
                projectId=project_id,
                scenarioId=scenario_id,
            ).single()
            if meta is None:
                raise ValueError(f"Proyek {project_id!r} atau skenario {scenario_id!r} tidak ditemukan di Neo4j.")

            req_rows = session.run(
                """
                MATCH (:Project {id: $projectId})-[:REQUIRES_COMPETENCY]->(s:Competency)
                RETURN s.id AS id, s.name AS name,
                       coalesce(s.skillType, '') AS skillType,
                       coalesce(s.directICT, true) AS directICT
                ORDER BY toLower(s.name)
                """,
                projectId=project_id,
            ).data()
            required_competencies = [
                CompetencyRef(
                    id=r["id"],
                    name=r["name"],
                    skill_type=r["skillType"],
                    direct_ict=bool(r["directICT"]),
                )
                for r in req_rows
            ]

            cand_rows = session.run(
                """
                MATCH (:Project {id: $projectId})-[:ELIGIBLE_CANDIDATE]->(c:Candidate)
                MATCH (c)-[av:AVAILABLE_IN]->(:Scenario {id: $scenarioId})
                OPTIONAL MATCH (c)-[:HAS_ASSESSMENT]->(a:Assessment)-[:ABOUT_COMPETENCY]->(s:Competency)
                RETURN c.id AS id, c.code AS code, c.name AS name,
                       coalesce(c.synthetic, true) AS synthetic,
                       av.available AS available,
                       collect(CASE WHEN a IS NOT NULL THEN {skillId: s.id, status: a.status} END) AS rawAssessments
                ORDER BY c.code
                """,
                projectId=project_id,
                scenarioId=scenario_id,
            ).data()
            candidates = [
                CandidateProfile(
                    id=r["id"],
                    code=r["code"],
                    name=r["name"],
                    available=bool(r["available"]),
                    assessments={
                        item["skillId"]: item["status"]
                        for item in r["rawAssessments"]
                        if item is not None
                    },
                    synthetic=bool(r["synthetic"]),
                )
                for r in cand_rows
            ]

        return ProjectSnapshot(
            project_id=project_id,
            project_name=meta["projectName"],
            scenario_id=scenario_id,
            scenario_name=meta["scenarioName"],
            required_competencies=required_competencies,
            candidates=candidates,
            max_team_size=max_team_size,
        )
    finally:
        driver.close()


if __name__ == "__main__":
    graph_store = load_graph_from_cypher()
    summary = summarize_graph_topology(graph_store)
    checks = verify_integrity(graph_store)
    print(json.dumps({"topology": summary, "integrity_checks": checks}, indent=2))
