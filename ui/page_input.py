"""Pilih proyek dan karyawan. Penyuntingan berlaku di sesi ini saja."""

import csv
import json
from collections import Counter
from dataclasses import replace
from datetime import datetime
from html import escape
from pathlib import Path

import streamlit as st
from rsbp_team import load_snapshot
from rsbp_team.model import Project
from src.neo4j_client import read_live
from src.scenario import scenario_record
from ui.presentation import (
    CUSTOM,
    DEMO,
    PROJECTS,
    STATES,
    PEOPLE,
    Scenario,
    go,
    heading,
    person,
    skill,
    table,
    tasks,
)


@st.cache_data
def catalog():
    with (Path(__file__).resolve().parents[1] / "data/clean/catalog.csv").open(
        encoding="utf8"
    ) as f:
        return {r["uri"]: r["name"] for r in csv.DictReader(f)}


def data_source():
    with st.expander(
        "Sumber data · " + st.session_state.get("source", "Snapshot JSON")
    ):
        source = st.radio(
            "Baca data dari", ["Snapshot JSON", "Neo4j"], horizontal=True, key="source"
        )
        if source == "Snapshot JSON":
            st.caption(
                "Data contoh tersimpan di proyek ini. Anda bisa mencoba semua langkah tanpa server."
            )
            return source, load_snapshot()
        uri = st.text_input("URI", "bolt://localhost:7687", key="cfg_uri")
        user = st.text_input("Pengguna", "neo4j", key="cfg_user")
        db = st.text_input("Database", "neo4j", key="cfg_db")
        pw = st.text_input("Kata sandi", type="password", key="cfg_pw")
        st.caption(
            "Aplikasi hanya membaca data. Kembali ke langkah pertama untuk memuat ulang."
        )
        if not pw:
            return source, None
        try:
            ds = read_live(uri, user, pw, db)
        except Exception:
            return source, None
        if DEMO not in ds.projects:
            return source, None
        return source, ds


def adjustments(ds, p, visible, prefix):
    edits = {}
    when = proof = None
    with st.expander("Ubah penilaian untuk simulasi"):
        if st.checkbox("Gunakan penilaian sementara", key=prefix + "edit"):
            st.caption(
                "Hilangkan centang untuk mengembalikan nilai semula. Perubahan tidak ditulis ke database."
            )
            when = st.datetime_input(
                "Waktu penilaian",
                key=prefix + "time",
                value=datetime.now().replace(microsecond=0),
            ).isoformat()
            proof = (
                st.text_input(
                    "Sumber penilaian", "Simulasi pengguna", key=prefix + "proof"
                ).strip()
                or None
            )
            for s in p.requires:
                st.markdown("**" + skill(ds.short(s)) + "**")
                cols = st.columns(3)
                for i, c in enumerate(visible):
                    before = ds.status(c, s)
                    val = cols[i % 3].selectbox(
                        person(c),
                        list(STATES),
                        index=list(STATES).index(before),
                        format_func=STATES.get,
                        key=prefix + f"rating:{c}:{s}",
                    )
                    if val != before:
                        edits[c, s] = val
    return replace(ds, assessments={**ds.assessments, **edits}), edits, when, proof


def configure():
    heading(
        1,
        "Siapa yang bisa mengerjakan proyek ini?",
        "Pilih proyek dan jumlah anggota. Cari tim terkecil atau siapkan cadangan jika satu orang sakit.",
    )
    source, ds = data_source()
    if ds is None:
        st.warning(
            "Buka Sumber data. Periksa alamat, akun dan isi Neo4j, atau pilih Snapshot JSON untuk memakai data lokal."
        )
        return
    left, right = st.columns([3, 2])
    pid = left.selectbox(
        "Proyek",
        [DEMO] + [i for i in sorted(ds.projects) if i != DEMO] + [CUSTOM],
        format_func=lambda i: PROJECTS.get(i, i),
        key="cfg_project",
    )
    limit = right.slider("Maksimal anggota dalam satu tim", 1, 4, 4, key="cfg_limit")
    reason = ""
    if pid == CUSTOM:
        labels = catalog()
        counts = Counter(labels.values())
        req = st.multiselect(
            "Keahlian wajib dari ESCO",
            sorted(labels, key=labels.get),
            format_func=lambda u: labels[u]
            + (" (" + u[-7:] + ")" if counts[labels[u]] > 1 else ""),
            key="custom-skills",
            placeholder="Cari keahlian, misalnya Haskell",
        )
        if not req:
            st.info("Pilih minimal satu keahlian untuk melihat profil karyawan.")
            return
        reason = st.text_input(
            "Alasan memilih keahlian ini", key="cfg_reason:" + "|".join(req)
        ).strip()
        p = Project(CUSTOM, "Proyek pilihan", tuple(req), tuple(sorted(ds.candidates)))
        ds = replace(
            ds,
            projects={**ds.projects, pid: p},
            competencies={**ds.competencies, **{u: labels[u] for u in req}},
        )
    p = ds.project(pid)
    # Urutan keahlian sama di profil, tabel kehilangan, dan bukti.
    p = replace(
        p, requires=tuple(sorted(p.requires, key=lambda u: list_order(ds.short(u))))
    )
    ds = replace(ds, projects={**ds.projects, pid: p})
    if pid == DEMO:
        st.write(
            "Perpustakaan akan membuka layanan peminjaman daring. Tim pengembang perlu mengerjakan tiga hal."
        )
        st.html(
            "<div class='tasks'>"
            + "".join(
                f"<div class='task'><b><i>0{i}</i>{escape(label)}</b>{escape(desc)}</div>"
                for i, (label, desc) in enumerate(tasks_list(ds, p), 1)
            )
            + "</div>"
        )
    elif pid != CUSTOM:
        st.write(
            "Keahlian wajib  ·  " + " · ".join(skill(ds.short(u)) for u in p.requires)
        )
    half, other = st.columns(2)
    small = (
        pid == DEMO
        and half.radio(
            "Kelompok karyawan",
            ["6 karyawan", "15 karyawan"],
            horizontal=True,
            key="cfg_pool",
        )
        == "6 karyawan"
    )
    visible = tuple(c for c in p.eligible if not small or c in "ABCDEF")
    excluded = other.multiselect(
        "Tidak tersedia sejak awal",
        visible,
        format_func=person,
        placeholder="Semua tersedia",
        key=f"cfg_excluded:{source}:{pid}:{small}",
        help="Orang di sini tidak bisa masuk tim atau menjadi pengganti. Untuk menguji satu anggota yang sakit, gunakan langkah 3.",
    )
    blocked = tuple(c for c in p.eligible if c not in visible or c in excluded)
    ds, changes, when, proof = adjustments(
        ds, p, visible, f"cfg_{source}:{pid}:{small}:"
    )
    record = scenario_record(
        ds, p, blocked, limit, source, reason, changes, when, proof
    )
    record.update(
        aliases={k: PEOPLE.get(k, k) for k in visible},
        excluded_at_start=excluded,
        group=list(visible),
        display_project=PROJECTS.get(pid, p.name),
    )
    for entry in record["requirements"]:
        if pid == DEMO:
            entry["task"] = tasks(entry["skill"], pid)
    case = Scenario(ds, p, limit, blocked, record)
    active = case.pool
    if not active:
        st.warning(
            "Tidak ada karyawan yang tersedia. Hapus setidaknya satu nama dari daftar pengecualian."
        )
        return
    st.subheader(f"Profil {len(active)} karyawan yang tersedia")
    order = p.requires
    table(
        ["Nama"] + [skill(ds.short(s)) for s in order],
        [[person(c)] + [STATES[ds.status(c, s)] for s in order] for c in active],
    )
    st.caption(
        "Nama dan penilaian bersifat fiktif. Hanya status Menguasai yang dihitung. Kode dalam kurung menghubungkan nama dengan data proyek."
    )
    if st.button(
        "Bandingkan tim", type="primary", icon=":material/arrow_forward:", key="compare"
    ):
        st.session_state.case = case
        go(2)
        st.rerun()
    with st.expander("Kebutuhan proyek dan data penilaian"):
        for entry in record["requirements"]:
            st.write(
                skill(entry["skill"]),
                "·",
                entry.get("task") or entry["reason"] or "Alasan belum dicatat.",
            )
        st.caption(
            "Waktu penilaian awal tidak tercatat. Nilai kosong disimpan sebagai null."
        )
        st.download_button(
            "Unduh data awal",
            json.dumps(record, ensure_ascii=False, indent=2),
            "skenario.json",
            "application/json",
        )


def list_order(label):
    return {"Python": 0, "SQL": 1, "Pengujian aplikasi": 2}.get(skill(label), 3)


def tasks_list(ds, p):
    for key in p.requires:
        yield skill(ds.short(key)), tasks(ds.short(key), p.id)
