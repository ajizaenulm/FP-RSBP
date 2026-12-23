"""Simulasi satu kursi pengganti, dari profil tim sampai bukti per keahlian."""

from __future__ import annotations
import sys
import json
from html import escape
from pathlib import Path
from typing import Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st
import streamlit.components.v1 as components
from src.schemas import ProjectSnapshot
from src.simulation import simulate_absence, evaluate_competency_support
from src.neo4j_client import snapshot
from rsbp_team import evaluate
from ui.page_explain import explain
from ui.presentation import PROJECTS
from ui.page_recommend import rankings
from ui.presentation import (
    DEMO,
    heading,
    name,
    names,
    notice,
    pct,
    person,
    skill,
    skills,
    table,
    tasks,
)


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
    supports_after = evaluate_competency_support(
        snapshot,
        [*team_members, *([replacement_code] if replacement_code else [])],
        excluded_codes={absent_code},
    )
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
            f'  "{_escape_dot(snapshot.project_id)}" -> "{_escape_dot(comp.id)}" [label="perlu", color="#555555"];'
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
    supports_after = evaluate_competency_support(
        snapshot,
        [*team_members, *([replacement_code] if replacement_code else [])],
        excluded_codes={absent_code},
    )
    support_by_id = {s.competency_id: s for s in supports_after}

    net = Network(
        cdn_resources="in_line",
        height="420px",
        width="100%",
        directed=True,
        bgcolor="#FFFFFF",
        font_color="#222222",
    )
    net.barnes_hut(gravity=-4000, spring_length=140)

    net.add_node(
        snapshot.project_id,
        label=PROJECTS.get(snapshot.project_id, snapshot.project_name),
        color="#4A90E2",
        shape="box",
    )
    for comp in snapshot.required_competencies:
        sup = support_by_id[comp.id]
        color = (
            "#2ECC71"
            if sup.h_count >= 2
            else ("#F1C40F" if sup.h_count == 1 else "#E74C3C")
        )
        net.add_node(
            comp.id,
            label=f"{skill(comp.name)} (H={sup.h_count}, U={sup.u_count})",
            color=color,
            shape="ellipse",
        )
        net.add_edge(snapshot.project_id, comp.id, label="perlu", color="#7F8C8D")

    for code in sorted(set(team_members)):
        cand = cand_by_code[code]
        is_absent = code == absent_code or not cand.available
        net.add_node(
            cand.id,
            label=f"{person(code)} ({'ABSEN' if is_absent else 'Aktif'})",
            color="#E74C3C" if is_absent else "#16A085",
            shape="box",
        )
        for comp in snapshot.required_competencies:
            if cand.assessments.get(comp.id) == "owned":
                net.add_edge(
                    cand.id,
                    comp.id,
                    label="hilang" if is_absent else "menguasai",
                    color="#E74C3C" if is_absent else "#27AE60",
                    dashes=is_absent,
                )

    if replacement_code and replacement_code in cand_by_code:
        rep = cand_by_code[replacement_code]
        net.add_node(
            rep.id,
            label=f"{person(rep.code)} (Pengganti)",
            color="#1E8449",
            shape="box",
        )
        for comp in snapshot.required_competencies:
            if rep.assessments.get(comp.id) == "owned":
                net.add_edge(
                    rep.id, comp.id, label="menguasai", color="#1E8449", width=3
                )

    return net.generate_html()


def team_options(case):
    choices = {}
    for report in rankings(case):
        if report.best:
            members = report.best.members
            choices["".join(members)] = names(members)
    if case.pid == DEMO and case.limit >= 2 and {"A", "D"}.issubset(case.pool):
        choices["AD"] = names("AD")
    for t in case.ds.teams.values():
        if (
            t.project == case.pid
            and len(t.members) <= case.limit
            and set(t.members) <= set(case.pool)
        ):
            choices["".join(t.members)] = names(t.members)
    choices["manual"] = "Pilih sendiri"
    return choices


def tile(label, ev):
    tone = "good" if ev.is_full else "lost"
    return (
        f"<div class='meter {tone}'><span>{escape(label)}</span>"
        f"<strong>{pct(ev.coverage)}</strong><small>{ev.supported} dari {ev.required} keahlian</small></div>"
    )


def states_file(case, team, absent, replacement, states):
    return json.dumps(
        {
            **case.record,
            "initial_team": team,
            "absent": absent,
            "replacement": replacement,
            "states": [
                dict(
                    condition=label,
                    active=[c for c in ev.members if c not in ev.unavailable],
                    covered=ev.supported,
                    required=ev.required,
                    providers={r.skill: r.providers for r in ev.requirements},
                )
                for label, ev in states
            ],
        },
        indent=2,
        ensure_ascii=False,
    )


def simulate(case):
    heading(
        3,
        "Jika satu orang absen, siapa yang bisa membantu?",
        "Pilih anggota yang berhalangan. Bandingkan keahlian yang masih tersedia sebelum dan sesudah memilih pengganti.",
    )
    choices = team_options(case)
    left, mid, right = st.columns([1.35, 1, 1.12])
    choice = left.selectbox(
        "Tim awal", list(choices), format_func=choices.get, key="team_choice"
    )
    if choice == "manual":
        previous = st.session_state.get("team_manual", [])
        if len(previous) > case.limit or not set(previous) <= set(case.pool):
            del st.session_state["team_manual"]
            st.error(f"Pilih maksimal {case.limit} orang dari karyawan yang tersedia.")
        team = tuple(
            st.multiselect(
                "Anggota tim",
                case.pool,
                max_selections=case.limit,
                key="team_manual",
                format_func=person,
                placeholder="Pilih satu atau beberapa nama",
            )
        )
    else:
        team = tuple(choice)
    if not team:
        st.info("Pilih anggota tim yang ingin diperiksa.")
        return
    if len(team) > case.limit or not set(team) <= set(case.pool):
        st.error("Periksa batas anggota dan ketersediaan karyawan.")
        return
    group = "".join(team)
    absent = mid.selectbox(
        "Siapa yang absen?",
        team,
        index=team.index("E") if "E" in team else len(team) - 1,
        format_func=person,
        key="absent_" + group,
    )
    snap = snapshot(case.ds, case.pid, case.blocked, case.limit)
    impact = simulate_absence(snap, team, absent)
    options = {r.candidate_code: r for r in impact.replacements if r.candidate_code}
    rep = right.selectbox(
        "Pengganti",
        [""] + list(options),
        key=f"rep_{group}_{absent}",
        disabled=not options,
        format_func=lambda c: person(c) if c else "Tanpa pengganti",
    )
    base = evaluate(case.ds, case.pid, team, case.blocked)
    after = evaluate(case.ds, case.pid, team, case.blocked + (absent,))
    states = [("Tim awal", base), (f"{name(absent)} absen", after)]
    final = None
    if rep:
        new_team = tuple(c for c in team if c != absent) + (rep,)
        final = evaluate(case.ds, case.pid, new_team, case.blocked + (absent,))
        states.append((f"{name(rep)} masuk", final))
    current = final or after
    st.html(
        "<div class='meters'>" + "".join(tile(l, ev) for l, ev in states) + "</div>"
    )
    lost = impact.newly_unsupported
    if not lost:
        kept = [
            f"{names(r.providers)} menguasai {skill(r.name)}."
            for r in after.requirements
            if r.supported and case.ds.status(absent, r.skill) == "owned"
        ]
        notice(
            (
                "Tidak ada keahlian tambahan yang hilang."
                if not base.is_full
                else "Semua keahlian tetap tersedia."
            ),
            (
                (" ".join(kept))
                if kept
                else "Tidak ada keahlian wajib yang hanya dikuasai anggota ini."
            ),
        )
    elif rep:
        opt = options[rep]
        missing = skills(r.name for r in current.requirements if not r.supported)
        notice(
            f"{name(rep)} dapat mengambil alih pekerjaan yang memerlukan {skills(opt.recovered_competencies)}.",
            f"Tim yang aktif terdiri dari {names(final.members)}. "
            + (
                "Semua kebutuhan terpenuhi."
                if current.is_full
                else f"Masih perlu dukungan untuk {missing}."
            ),
            not current.is_full,
        )
    else:
        detail = (
            (
                "Tim perlu bantuan untuk "
                + ", ".join(tasks(label, case.pid).lower() for label in lost)
                + ". "
            )
            if case.pid == DEMO
            else ""
        )
        notice(
            f"Saat {name(absent)} absen, tim kehilangan keahlian {skills(lost)}.",
            detail
            + (
                "Pilih pengganti di atas untuk melihat hasilnya."
                if options
                else "Tidak ada pengganti yang dapat memulihkan keahlian tersebut."
            ),
            True,
        )
    if not base.is_full:
        st.caption(
            "Sejak awal, belum semua kebutuhan terpenuhi. Pemulihan dinilai terhadap keahlian yang hilang akibat absensi."
        )
    st.subheader("Siapa yang menguasai setiap keahlian?")
    table(
        ["Keahlian"] + [label for label, _ in states],
        [
            [skill(row.name)]
            + [names(ev.requirements[i].providers) for _, ev in states]
            for i, row in enumerate(base.requirements)
        ],
    )
    st.caption(
        "Tanda — berarti belum ada yang tercatat menguasai keahlian itu. Persentase mengukur cakupan keahlian."
    )
    if options:
        st.subheader("Pilihan pengganti untuk satu posisi")
        if not any(opt.replacement_type == "full" for opt in options.values()):
            st.warning(
                "Tidak ada satu pengganti yang memulihkan seluruh keahlian yang hilang."
            )
        table(
            ["Karyawan", "Pemulihan", "Dapat mengambil alih", "Masih hilang"],
            [
                [
                    person(c),
                    "Penuh" if r.replacement_type == "full" else "Sebagian",
                    skills(r.recovered_competencies),
                    skills(r.remaining_unsupported),
                ]
                for c, r in options.items()
            ],
        )
    explain(case, base, after, final)
    with st.expander("Graf interaktif dan hasil simulasi"):
        if st.checkbox("Tampilkan hubungan antarsimpul"):
            st.caption(
                "Garis putus-putus menunjukkan kemampuan anggota yang absen. Hanya hubungan aktif yang dihitung."
            )
            components.html(
                build_pyvis_html(snap, team, absent, rep or None), height=460
            )
        st.download_button(
            "Unduh hasil simulasi",
            states_file(case, team, absent, rep or None, states),
            "hasil-simulasi.json",
            "application/json",
        )


if __name__ == "__main__":
    from ui.app import main

    main()
