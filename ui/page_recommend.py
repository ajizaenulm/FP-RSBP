"""Dua urutan prioritas yang memakai persyaratan awal yang sama."""

from html import escape
import streamlit as st
from rsbp_team import search_teams
from rsbp_team.search import verify_result
from ui.presentation import count, go, heading, name, names, notice, pct, skill, table


def rankings(case):
    return [
        search_teams(case.ds, case.pid, case.blocked, case.limit, mode, top_n=1940)
        for mode in ("compact", "resilient")
    ]


def describe(ev):
    single = ev.single_providers
    if not single:
        return "Setiap keahlian dikuasai oleh setidaknya dua anggota. Saat satu absen, masih ada cadangan."
    return " ".join(
        f"Hanya {name(r.providers[0])} yang menguasai {skill(r.name) if skill(r.name) in ('SQL','Python') else skill(r.name).lower()}."
        for r in single
    )


def score(label, value):
    return (
        f"<div class='score'><span>{label}</span><b>{pct(value)}</b></div>"
        f"<div class='track'><i class='{'warn' if value<1 else ''}' style='width:{float(value)*100}%'></i></div>"
    )


def card(case, report):
    team = report.best
    ev, _ = verify_result(case.ds, case.pid, team, case.blocked)
    compact = report.mode == "compact"
    title = "Tim dengan anggota minimum" if compact else "Tim dengan cadangan keahlian"
    if not compact and team.w < 1:
        title = "Tim dengan cakupan terbaik saat absen"
    with st.container(border=True):
        st.html(
            f"<div class='team-title'>{title}</div><div class='team-names'>{escape(names(team.members))}</div>"
            + score("Saat semua hadir", team.coverage)
            + score("Terendah jika satu absen", team.w)
        )
        st.write(describe(ev))
        if report.tied_with_best:
            st.caption(
                f"{count(report.tied_with_best+1)} tim setara. Urutan tampilan mengikuti kode karyawan."
            )
        else:
            st.caption("Satu tim menempati peringkat pertama untuk prioritas ini.")
        st.button(
            f"Uji tim {team.size} orang",
            key="test_" + report.mode,
            type="primary",
            on_click=go,
            args=(3, "".join(team.members)),
            width="stretch",
        )


def compare(case):
    heading(
        2,
        "Tim mana yang sebaiknya dipilih?",
        "Lihat berapa banyak keahlian yang tetap tersedia ketika setiap anggota bergantian absen.",
    )
    a, b = rankings(case)
    st.caption(
        f"{count(a.full_coverage)} dari {count(a.examined)} kombinasi memenuhi semua kebutuhan awal."
    )
    if not a.best:
        missing = [
            skill(case.ds.short(s))
            for s in case.project.requires
            if not any(case.ds.status(c, s) == "owned" for c in case.pool)
        ]
        st.warning(
            (
                "Belum ada yang tercatat menguasai "
                + ", ".join(missing)
                + ". Periksa penilaian karyawan."
            )
            if missing
            else f"Belum ada tim yang memenuhi semua kebutuhan dengan batas {case.limit} orang. Coba naikkan batas anggota."
        )
        table(
            ["Keahlian", "Menguasai", "Belum dinilai"],
            [
                [skill(case.ds.short(s))]
                + [
                    sum(case.ds.status(c, s) == status for c in case.pool)
                    for status in ("owned", "unknown")
                ]
                for s in case.project.requires
            ],
        )
    else:
        if a.best.members == b.best.members:
            notice(
                "Kedua prioritas memilih tim yang sama.",
                "Tim terkecil ini juga mempertahankan paling banyak keahlian jika satu orang absen.",
            )
            card(case, a)
        else:
            for col, report in zip(st.columns(2), [a, b]):
                with col:
                    card(case, report)
            n = len(case.project.requires)
            added = set(b.best.members) - set(a.best.members)
            if set(a.best.members) < set(b.best.members):
                msg = f"Dengan menambahkan {names(sorted(added))}, "
            else:
                msg = "Dengan memilih tim kedua, "
            notice(
                "Apa manfaat anggota tambahan?",
                msg
                + f"jumlah keahlian yang tetap tersedia dalam kondisi terburuk naik dari {int(a.best.w*n)} menjadi {int(b.best.w*n)} dari {n}.",
            )
        with st.expander("Urutan rekomendasi dan alternatif setara"):
            st.caption(
                "Pilihan pertama mencari tim terkecil. Jika ukurannya sama, tim yang kehilangan lebih sedikit keahlian saat satu orang absen didahulukan. Pilihan kedua mengutamakan keahlian yang tetap tersedia, lalu memilih jumlah anggota paling sedikit."
            )
            for r, label in [(a, "Anggota minimum"), (b, "Cadangan keahlian")]:
                st.write("**" + label + "**")
                table(
                    ["Tim", "Anggota", "Saat lengkap", "Terendah saat absen"],
                    [
                        [names(t.members), t.size, pct(t.coverage), pct(t.w)]
                        for t in r.results[: max(5, r.tied_with_best + 1)]
                    ],
                )
    st.button(
        "Pilih sendiri anggota tim",
        key="custom_team",
        icon=":material/group_add:",
        on_click=go,
        args=(3, "manual"),
    )
