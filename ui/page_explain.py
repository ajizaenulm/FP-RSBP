"""Bukti untuk susunan yang benar-benar aktif pada setiap kondisi."""

import streamlit as st
from graphviz import Graph
from rsbp_team import resilience
from src.coverage_graph import network
from src.explainer import evidence
from src.neo4j_client import snapshot
from ui.presentation import STATUS, name, names, pct, person, skill, skills, table


def graph(ev):
    dot = Graph(
        graph_attr={
            "rankdir": "LR",
            "bgcolor": "transparent",
            "nodesep": "0.3",
            "ranksep": "1.3",
        },
        node_attr={
            "fontname": "Arial",
            "shape": "box",
            "style": "rounded,filled",
            "fontsize": "12",
            "margin": "0.24,0.12",
        },
    )
    for c in ev.members:
        if c not in ev.unavailable:
            dot.node(c, person(c), color="#5985AB", fillcolor="#E6F2FC")
    for i, r in enumerate(ev.requirements):
        color, bg = ("#0B796B", "#DEF5ED") if r.supported else ("#B66E24", "#FFF1D6")
        dot.node(
            "s" + str(i),
            f"{skill(r.name)} ({len(r.providers)})",
            color=color,
            fillcolor=bg,
        )
        for c in r.providers:
            dot.edge(c, "s" + str(i), color="#65869F")
    return dot.source


def explain(case, baseline, after, final):
    rs = resilience(case.ds, case.pid, baseline.members, case.blocked)
    with st.expander("Apa yang terjadi jika anggota lain absen?"):
        table(
            ["Yang absen", "Keahlian yang hilang", "Masih terpenuhi"],
            [
                [person(l.member), skills(r.name for r in l.lost), pct(l.coverage)]
                for l in rs.losses
            ],
        )
        st.write(
            f"Cakupan terendah tim awal adalah **{pct(rs.w)}**. Angka ini dihitung sebelum ada pengganti."
        )
    with st.expander("Graf keahlian dan bukti penilaian"):
        states = {"Tim awal": baseline, "Setelah absen": after}
        if final is not None:
            states["Setelah diganti"] = final
        ev = states[
            st.radio(
                "Kondisi yang diperiksa",
                list(states),
                index=len(states) - 1,
                horizontal=True,
                key="evidence_" + str(len(states)),
            )
        ]
        metrics = network(ev)
        st.caption(
            "Garis menghubungkan karyawan yang hadir dengan keahlian yang dikuasainya. Angka dalam kurung menunjukkan jumlah penyedia. Simpul tanpa garis tetap dihitung."
        )
        st.graphviz_chart(graph(ev), width="content")
        st.caption(
            f"{metrics['simpul']} simpul · {metrics['relasi']} hubungan penguasaan · {metrics['komponen']} komponen terhubung"
        )
        table(
            ["Keahlian", "Menguasai (H)", "Belum dinilai (U)", "Status"],
            [
                [
                    skill(r.name),
                    f"{len(r.providers)} · {names(r.providers)}",
                    f"{len(r.unknown)} · {names(r.unknown)}",
                    STATUS[r.status],
                ]
                for r in ev.requirements
            ],
        )
        st.caption(
            "C menghitung proporsi keahlian dengan H minimal satu. W adalah C terkecil jika satu anggota bergantian absen. Hanya anggota yang hadir masuk hitungan H dan U."
        )
        snap = snapshot(case.ds, case.pid, ev.unavailable, case.limit)
        st.json(evidence(snap, ev.members).evidence_items, expanded=False)
