"""Subgraf bipartit anggota hadir dan kebutuhan aktif. Simpul terisolasi tetap dihitung."""

import networkx as nx


def network(ev):
    g = nx.Graph()
    active = set(ev.members) - ev.unavailable
    g.add_nodes_from(sorted(active), bipartite=0)
    for r in ev.requirements:
        g.add_node(r.skill, bipartite=1)
        g.add_edges_from((c, r.skill) for c in r.providers)
    return dict(
        anggota_aktif=len(active),
        simpul=len(g),
        relasi=g.number_of_edges(),
        komponen=nx.number_connected_components(g),
        derajat_penyedia={r.name: g.degree(r.skill) for r in ev.requirements},
        derajat_anggota={c: g.degree(c) for c in sorted(active)},
        tunggal=len(ev.single_providers),
        cakupan=str(ev.coverage),
    )
