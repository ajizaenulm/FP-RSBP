import streamlit as st
from graphviz import Graph
from rsbp_team import explain, resilience
from src.explainer import evidence
from src.coverage_graph import network


def show_team(ds, p, team, absent, snap):
    rs = resilience(ds, p.id, team, absent)
    ev = rs.baseline
    metrics = network(ev)
    for col, (label, val) in zip(
        st.columns(4),
        [
            ("Cakupan", f"{ev.supported}/{ev.required}"),
            ("Ketahanan W", str(rs.w)),
            ("Satu penyedia", len(ev.single_providers)),
            ("Komponen graf", metrics["komponen"]),
        ],
    ):
        col.metric(label, val)
    st.dataframe(
        [
            {
                "Kebutuhan": r.name,
                "Penyedia": ", ".join(r.providers) or "–",
                "H": len(r.providers),
                "U": len(r.unknown),
                "Status": r.label,
            }
            for r in ev.requirements
        ],
        hide_index=True,
    )
    dot = Graph(
        graph_attr={"rankdir": "LR", "bgcolor": "transparent"},
        node_attr={"fontname": "Arial", "shape": "box"},
    )
    for c in team:
        if c not in absent:
            dot.node(c, "Kandidat " + c, color="#195889")
    for i, r in enumerate(ev.requirements):
        dot.node("s" + str(i), r.name, color="#007592" if r.supported else "#BC5428")
        for c in r.providers:
            dot.edge(c, "s" + str(i))
    st.graphviz_chart(dot.source)
    with st.expander("Jejak bukti dan derajat simpul"):
        for msg in explain(ds, ev):
            st.write(msg)
        report = evidence(snap, team)
        st.caption(report.summary)
        for line in report.data_completeness_notes:
            st.write(line)
        st.json(report.evidence_items, expanded=False)
        st.json(metrics, expanded=False)
        st.caption(
            "Hanya hubungan penguasaan yang terkonfirmasi yang membentuk sisi. Simpul terisolasi tetap masuk hitungan."
        )
