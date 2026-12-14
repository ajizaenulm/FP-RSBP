import streamlit as st
from rsbp_team import search_teams
from rsbp_team.search import candidate_pool, verify_result


def recommend(ds, p, limit, absent):
    pool = candidate_pool(ds, p.id, absent)
    a, b = [
        search_teams(ds, p.id, absent, limit, mode, top_n=2000)
        for mode in ("compact", "resilient")
    ]

    def fmt(number):
        return f"{number:,}".replace(",", ".")

    st.write(
        f"{len(pool)} kandidat tersedia. Dari {fmt(a.examined)} kombinasi, {fmt(a.full_coverage)} tim memenuhi semua kebutuhan."
    )
    if not a.best:
        if not pool:
            st.warning("Semua kandidat absen.")
            return
        missing = [
            ds.short(s)
            for s in p.requires
            if not any(ds.status(c, s) == "owned" for c in pool)
        ]
        if missing:
            st.warning(
                "Belum ada penyedia terkonfirmasi untuk " + ", ".join(missing) + "."
            )
        else:
            st.warning(
                f"Tidak ada tim lengkap dengan batas {limit} orang. Coba tambah batas anggota."
            )
        st.dataframe(
            [
                {
                    "Kompetensi": ds.short(s),
                    "Menguasai": sum(ds.status(c, s) == "owned" for c in pool),
                    "Belum dinilai": sum(ds.status(c, s) == "unknown" for c in pool),
                }
                for s in p.requires
            ],
            hide_index=True,
        )
        return
    for col, r, title, why in zip(
        st.columns(2),
        [a, b],
        ["Tim ringkas", "Tim tahan gangguan"],
        [
            "Anggota paling sedikit, lalu W tertinggi.",
            "W tertinggi, lalu anggota paling sedikit.",
        ],
    ):
        with col:
            ev, rs = verify_result(ds, p.id, r.best, absent)
            st.subheader(title)
            st.caption(why)
            st.metric("Pilihan teratas", " + ".join(r.best.members))
            st.write(f"Cakupan **{r.best.coverage}** dan ketahanan **{r.best.w}**.")
            if r.tied_with_best:
                st.caption(
                    f"{r.tied_with_best + 1} tim sama baiknya. Urutan mengikuti kode kandidat."
                )
            st.dataframe(
                [
                    {
                        "Tim": " + ".join(x.members),
                        "Anggota": x.size,
                        "C": str(x.coverage),
                        "W": str(x.w),
                    }
                    for x in r.results[: max(5, r.tied_with_best + 1)]
                ],
                height=212,
                hide_index=True,
            )
            with st.expander("Dukungan " + title.lower()):
                st.dataframe(
                    [
                        {
                            "Kompetensi": x.name,
                            "Penyedia": ", ".join(x.providers),
                            "H": len(x.providers),
                            "U": len(x.unknown),
                            "Status": x.label,
                        }
                        for x in ev.requirements
                    ],
                    hide_index=True,
                )
                if ev.single_providers:
                    st.warning(
                        "Satu penyedia untuk "
                        + ", ".join(x.name for x in ev.single_providers)
                    )
    st.caption(
        "C = proporsi kebutuhan yang terpenuhi. W = nilai C terendah jika satu anggota absen."
    )
