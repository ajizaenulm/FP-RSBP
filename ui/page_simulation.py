"""Step 5 — Halaman Streamlit simulasi ketidakhadiran, rekomendasi pengganti & visualisasi graf.

Branch : dev/aji
Owner  : Aji Zaenul Musthofa (5025241065)
Jalankan mandiri:
    streamlit run ui/page_simulation.py
Atau panggil dari ui/app.py:
    from ui.page_simulation import render_simulation_page
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.network_eval import (
    DEFAULT_CYPHER_PATH,
    GraphStore,
    build_project_snapshot,
    evaluate_team_network,
    fetch_project_snapshot_from_neo4j,
    get_team_info,
    load_graph_from_cypher,
)
from src.schemas import ProjectSnapshot
from src.simulation import (
    evaluate_all_member_losses,
    evaluate_competency_support,
    evaluate_team,
    simulate_absence,
)

STATUS_LABELS_ID: dict[str, str] = {
    "backed_up": "Memiliki cadangan penyedia tercatat",
    "single_provider": "Penyedia tunggal (telah dinilai)",
    "single_provider_unconfirmed_backup": "Satu penyedia, cadangan belum dinilai",
    "unsupported": "Tidak tercakup dalam model",
    "unconfirmed": "Cakupan belum dapat dikonfirmasi",
}

REPLACEMENT_LABELS_ID: dict[str, str] = {
    "full": "Pengganti penuh",
    "partial": "Pengganti parsial",
    "none": "Tidak ada pengganti tunggal",
}


@st.cache_resource(show_spinner=False)
def _cached_cypher_store(path_str: str) -> GraphStore:
    return load_graph_from_cypher(path_str)


def _escape_dot(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def build_subgraph_dot(
    snapshot: ProjectSnapshot,
    team_members: Sequence[str],
    absent_code: str,
    replacement_code: str | None = None,
) -> str:
    """Bangun representasi Graphviz DOT untuk subgraf Proyek–Tim–Kandidat–Kompetensi."""
    cand_by_code = {c.code: c for c in snapshot.candidates}
    supports_after = evaluate_competency_support(snapshot, team_members, excluded_codes={absent_code})
    support_by_id = {s.competency_id: s for s in supports_after}

    lines = [
        "digraph TeamSubgraph {",
        '  rankdir="LR";',
        '  node [fontname="Helvetica", fontsize=10];',
        '  edge [fontname="Helvetica", fontsize=9];',
        f'  "{_escape_dot(snapshot.project_id)}" [label="Proyek\\n{_escape_dot(snapshot.project_name)}", shape=box, style="filled,rounded", fillcolor="#DCEBFF", color="#2B5B84"];',
    ]

    for comp in snapshot.required_competencies:
        sup = support_by_id[comp.id]
        if sup.h_count >= 2:
            fill, border = "#D9F2E6", "#1E7E34"
        elif sup.h_count == 1:
            fill, border = "#FFF4CC", "#B7791F"
        else:
            fill, border = "#FADBD8", "#C0392B"
        lines.append(
            f'  "{_escape_dot(comp.id)}" [label="{_escape_dot(comp.name)}\\n(H={sup.h_count}, U={sup.u_count})", shape=ellipse, style="filled", fillcolor="{fill}", color="{border}"];'
        )
        lines.append(
            f'  "{_escape_dot(snapshot.project_id)}" -> "{_escape_dot(comp.id)}" [label="REQUIRES", color="#555555"];'
        )

    for code in sorted(set(team_members)):
        cand = cand_by_code[code]
        is_absent = code == absent_code or not cand.available
        if is_absent:
            lines.append(
                f'  "{_escape_dot(cand.id)}" [label="{_escape_dot(cand.name)}\\n(ABSEN)", shape=box, style="filled,dashed", fillcolor="#F5B7B1", color="#922B21"];'
            )
        else:
            lines.append(
                f'  "{_escape_dot(cand.id)}" [label="{_escape_dot(cand.name)}\\n(Aktif)", shape=box, style="filled", fillcolor="#E8F8F5", color="#117864"];'
            )

        for comp in snapshot.required_competencies:
            if cand.assessments.get(comp.id) == "owned":
                if is_absent:
                    lines.append(
                        f'  "{_escape_dot(cand.id)}" -> "{_escape_dot(comp.id)}" [label="hilang", style="dashed", color="#C0392B"];'
                    )
                else:
                    lines.append(
                        f'  "{_escape_dot(cand.id)}" -> "{_escape_dot(comp.id)}" [label="owned", color="#1E8449"];'
                    )

    if replacement_code and replacement_code in cand_by_code:
        rep = cand_by_code[replacement_code]
        lines.append(
            f'  "{_escape_dot(rep.id)}" [label="{_escape_dot(rep.name)}\\n(Pengganti)", shape=box, style="filled,bold", fillcolor="#D4EFDF", color="#196F3D"];'
        )
        for comp in snapshot.required_competencies:
            if rep.assessments.get(comp.id) == "owned":
                lines.append(
                    f'  "{_escape_dot(rep.id)}" -> "{_escape_dot(comp.id)}" [label="pulihkan", style="bold", color="#196F3D"];'
                )

    lines.append("}")
    return "\n".join(lines)


def build_pyvis_html(
    snapshot: ProjectSnapshot,
    team_members: Sequence[str],
    absent_code: str,
    replacement_code: str | None = None,
) -> str:
    """Bangun HTML graf interaktif PyVis untuk subgraf simulasi."""
    from pyvis.network import Network

    cand_by_code = {c.code: c for c in snapshot.candidates}
    supports_after = evaluate_competency_support(snapshot, team_members, excluded_codes={absent_code})
    support_by_id = {s.competency_id: s for s in supports_after}

    net = Network(cdn_resources="in_line", height="420px", width="100%", directed=True, bgcolor="#FFFFFF", font_color="#222222")
    net.barnes_hut(gravity=-4000, spring_length=140)

    net.add_node(
        snapshot.project_id,
        label=f"Proyek: {snapshot.project_name}",
        color="#4A90E2",
        shape="box",
    )
    for comp in snapshot.required_competencies:
        sup = support_by_id[comp.id]
        color = "#2ECC71" if sup.h_count >= 2 else ("#F1C40F" if sup.h_count == 1 else "#E74C3C")
        net.add_node(
            comp.id,
            label=f"{comp.name} (H={sup.h_count}, U={sup.u_count})",
            color=color,
            shape="ellipse",
        )
        net.add_edge(snapshot.project_id, comp.id, label="REQUIRES", color="#7F8C8D")

    for code in sorted(set(team_members)):
        cand = cand_by_code[code]
        is_absent = code == absent_code or not cand.available
        net.add_node(
            cand.id,
            label=f"{cand.name} ({'ABSEN' if is_absent else 'Aktif'})",
            color="#E74C3C" if is_absent else "#16A085",
            shape="box",
        )
        for comp in snapshot.required_competencies:
            if cand.assessments.get(comp.id) == "owned":
                net.add_edge(
                    cand.id,
                    comp.id,
                    label="hilang" if is_absent else "owned",
                    color="#E74C3C" if is_absent else "#27AE60",
                    dashes=is_absent,
                )

    if replacement_code and replacement_code in cand_by_code:
        rep = cand_by_code[replacement_code]
        net.add_node(rep.id, label=f"{rep.name} (Pengganti)", color="#1E8449", shape="box")
        for comp in snapshot.required_competencies:
            if rep.assessments.get(comp.id) == "owned":
                net.add_edge(rep.id, comp.id, label="pulihkan", color="#1E8449", width=3)

    return net.generate_html()


def render_simulation_page(
    snapshot: ProjectSnapshot | None = None,
    team_members: Sequence[str] | None = None,
) -> None:
    """Render halaman simulasi ketidakhadiran & visualisasi subgraf di Streamlit."""
    st.header("Simulasi Ketidakhadiran, Kandidat Pengganti & Visualisasi Subgraf")
    st.caption(
        "Seluruh profil kandidat, penilaian, proyek, tim, dan ketersediaan pada prototipe ini "
        "merupakan data sintetis (bukan data observasi individu nyata)."
    )

    if snapshot is None or team_members is None:
        store = _cached_cypher_store(str(DEFAULT_CYPHER_PATH))
        with st.sidebar:
            st.subheader("Konfigurasi Simulasi")
            source_mode = st.radio(
                "Sumber Knowledge Graph",
                options=["RSBP_ALL_IN_ONE.cypher (Lokal)", "Neo4j 5.26 (.env)"],
                index=0,
            )
            team_ids = sorted(store.nodes_with_label("Team").keys())
            use_preset = st.checkbox("Gunakan tim preset dari skrip Cypher", value=True)

            if use_preset:
                selected_team_id = st.selectbox(
                    "Pilih Tim Preset",
                    options=team_ids,
                    index=team_ids.index("team:compact") if "team:compact" in team_ids else 0,
                    format_func=lambda tid: f"{tid} — {store.nodes[tid]['name']}",
                )
                project_id, preset_members = get_team_info(store, selected_team_id)
                team_members = preset_members
            else:
                project_ids = sorted(store.nodes_with_label("Project").keys())
                project_id = st.selectbox(
                    "Pilih Proyek",
                    options=project_ids,
                    index=project_ids.index("project:demo") if "project:demo" in project_ids else 0,
                    format_func=lambda pid: f"{pid} — {store.nodes[pid]['name']}",
                )
                all_codes = sorted(c["code"] for c in store.nodes_with_label("Candidate").values())
                team_members = tuple(
                    st.multiselect("Pilih Anggota Tim (maks. 4)", options=all_codes, default=["D", "E"])
                )

            scenario_ids = sorted(store.nodes_with_label("Scenario").keys())
            scenario_id = st.selectbox(
                "Skenario Dasar",
                options=scenario_ids,
                index=scenario_ids.index("scenario:baseline") if "scenario:baseline" in scenario_ids else 0,
                format_func=lambda sid: f"{sid} — {store.nodes[sid]['name']}",
            )
            max_team_size = st.slider("Batas Anggota Tim", min_value=1, max_value=4, value=4)

        if not team_members:
            st.warning("Pilih minimal satu anggota tim untuk menjalankan simulasi.")
            return

        if source_mode == "Neo4j 5.26 (.env)":
            try:
                snapshot = fetch_project_snapshot_from_neo4j(
                    project_id=project_id,
                    scenario_id=scenario_id,
                    max_team_size=max_team_size,
                )
            except Exception:
                st.error("Gagal terhubung ke Neo4j lokal. Periksa konfigurasi .env dan basis data.")
                st.info("Beralih ke sumber `RSBP_ALL_IN_ONE.cypher (Lokal)` di sidebar untuk mode offline.")
                return
        else:
            snapshot = build_project_snapshot(
                store=store,
                project_id=project_id,
                scenario_id=scenario_id,
                max_team_size=max_team_size,
            )

    if len(set(team_members)) > snapshot.max_team_size:
        st.warning("Ukuran tim melebihi batas anggota. Kurangi anggota atau naikkan batas.")
        return
    active = [c.code for c in snapshot.candidates if c.code in team_members and c.available]
    if not active:
        st.info("Semua anggota sudah tidak tersedia. Pilih anggota aktif untuk simulasi.")
        return
    team_eval = evaluate_team(snapshot, team_members)
    net_metrics = evaluate_team_network(snapshot, team_members)

    st.subheader(f"Proyek: {snapshot.project_name} ({snapshot.project_id})")
    st.write(
        f"**Skenario dasar:** `{snapshot.scenario_id}` ({snapshot.scenario_name}) | "
        f"**Anggota tim ({len(team_eval.members)}/{snapshot.max_team_size}):** {', '.join(team_eval.members)}"
    )

    absent_code = st.selectbox(
        "Pilih satu anggota yang dinyatakan tidak tersedia (absen):",
        options=active,
        index=active.index("E") if "E" in active else 0,
        key=f"loss:{snapshot.project_id}:{snapshot.scenario_id}:{team_eval.members}",
        format_func=lambda code: f"Kandidat {code}",
    )

    impact = simulate_absence(snapshot, team_eval.members, absent_code)
    delta_cov = impact.coverage_after - impact.coverage_before

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Cakupan Awal C(p, T)", f"{impact.coverage_before:.2%}")
    c2.metric("Cakupan Setelah Absen", f"{impact.coverage_after:.2%}", delta=f"{delta_cov:+.2%}")
    c3.metric("Ketahanan Tim W(p, T)", f"{team_eval.resilience_w:.2%}")
    c4.metric("Penyedia Tunggal (Awal)", str(team_eval.single_provider_count))

    # 1. Perbandingan status per kompetensi
    st.subheader("1. Perubahan Dukungan Kompetensi Wajib")
    supports_before = evaluate_competency_support(snapshot, team_eval.members)
    supports_after = evaluate_competency_support(
        snapshot, team_eval.members, excluded_codes={absent_code}
    )
    comp_rows = []
    for before, after in zip(supports_before, supports_after):
        lost = before.h_count > 0 and after.h_count == 0
        comp_rows.append(
            {
                "Kompetensi": before.competency_name,
                "Penyedia Awal": ", ".join(before.providers) or "-",
                "Status Awal": STATUS_LABELS_ID[before.status],
                "Penyedia Setelah Absen": ", ".join(after.providers) or "-",
                "Status Setelah Absen": STATUS_LABELS_ID[after.status],
                "Kehilangan Dukungan": "Ya" if lost else "Tidak",
            }
        )
    st.dataframe(pd.DataFrame(comp_rows), width="stretch", hide_index=True)

    # 2. Kandidat pengganti
    st.subheader("2. Rekomendasi Kandidat Pengganti")
    selected_replacement: str | None = None
    if not impact.newly_unsupported:
        st.success(
            f"Tidak ada kompetensi yang kehilangan dukungan saat Kandidat {absent_code} tidak tersedia."
        )
    else:
        st.warning(
            "Kompetensi kehilangan dukungan: " + ", ".join(impact.newly_unsupported)
        )
        if not any(opt.replacement_type=="full" for opt in impact.replacements):
            st.info("Tidak ada satu pengganti yang memulihkan seluruh kompetensi yang hilang.")
        rep_rows = [
            {
                "Kandidat": f"Kandidat {opt.candidate_code}" if opt.candidate_code else "-",
                "Kategori": REPLACEMENT_LABELS_ID[opt.replacement_type],
                "Memulihkan": ", ".join(opt.recovered_competencies) or "-",
                "Masih Tersisa": ", ".join(opt.remaining_unsupported) or "-",
            }
            for opt in impact.replacements
        ]
        st.dataframe(pd.DataFrame(rep_rows), width="stretch", hide_index=True)

        valid_rep_codes = [opt.candidate_code for opt in impact.replacements if opt.candidate_code]
        if valid_rep_codes:
            preview_choice = st.selectbox(
                "Pratinjau kandidat pengganti pada visualisasi graf:",
                options=["(Tanpa pengganti)"] + valid_rep_codes,
                format_func=lambda val: val if val.startswith("(") else f"Kandidat {val}",
            )
            if not preview_choice.startswith("("):
                selected_replacement = preview_choice

    # 3. Ringkasan kehilangan setiap anggota & evaluasi subgraf
    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("3. Simulasi Kehilangan Tiap Anggota")
        all_losses = evaluate_all_member_losses(snapshot, team_eval.members)
        loss_df = pd.DataFrame(
            [
                {
                    "Anggota Absen": f"Kandidat {item.absent_code}",
                    "Cakupan Sesudah": f"{item.coverage_after:.2%}",
                    "Kehilangan Dukungan": ", ".join(item.newly_unsupported) or "-",
                }
                for item in all_losses if item.absent_code in active
            ]
        )
        st.dataframe(loss_df, width="stretch", hide_index=True)

    with col_right:
        st.subheader("4. Evaluasi Subgraf Tim Aktif")
        deg_df = pd.DataFrame(
            [
                {"Kompetensi Wajib": name, "Degree Penyedia (H)": deg}
                for name, deg in net_metrics.competency_provider_degree.items()
            ]
        )
        st.dataframe(deg_df, width="stretch", hide_index=True)
        st.caption(
            f"Subgraf aktif: {net_metrics.subgraph_node_count} node, "
            f"{net_metrics.subgraph_edge_count} relasi PROVIDES, "
            f"{net_metrics.connected_component_count} komponen terhubung."
        )

    # 4. Visualisasi graf
    st.subheader("5. Visualisasi Subgraf Proyek–Tim–Kandidat–Kompetensi")
    use_pyvis = st.checkbox("Tampilkan graf interaktif (PyVis)", value=False)
    if use_pyvis:
        html_str = build_pyvis_html(
            snapshot, team_eval.members, absent_code, replacement_code=selected_replacement
        )
        components.html(html_str, height=440, scrolling=False)
    else:
        dot = build_subgraph_dot(
            snapshot, team_eval.members, absent_code, replacement_code=selected_replacement
        )
        st.graphviz_chart(dot, width="stretch")


if __name__ == "__main__":
    st.set_page_config(
        page_title="FP-RSBP — Simulasi Ketidakhadiran & Subgraf Tim",
        layout="wide",
    )
    render_simulation_page()
