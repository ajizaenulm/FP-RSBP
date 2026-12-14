from pathlib import Path
from dataclasses import replace
from collections import Counter
import csv
import streamlit as st
from rsbp_team import load_snapshot
from src.scenario import scenario_record
from src.neo4j_client import read_live
import json
from datetime import datetime
from rsbp_team.model import Project, OWNED, DEVELOPING, UNKNOWN


@st.cache_data
def catalog():
    with (Path(__file__).resolve().parents[1] / "data/clean/catalog.csv").open(
        encoding="utf8"
    ) as f:
        return {r["uri"]: r["name"] for r in csv.DictReader(f)}


def inputs():
    st.header("Pengaturan proyek")
    source = st.radio("Sumber data", ["Snapshot JSON", "Neo4j"], horizontal=True)
    if source == "Neo4j":
        uri = st.text_input("URI", "bolt://localhost:7687")
        user = st.text_input("Pengguna", "neo4j")
        pw = st.text_input("Kata sandi", type="password")
        db = st.text_input("Database", "neo4j")
        try:
            ds = read_live(uri, user, pw, db)
        except Exception:
            st.error(
                "Koneksi atau data tidak valid. Periksa konfigurasi dan hasil impor."
            )
            st.stop()
    else:
        ds = load_snapshot()
    custom = "project:custom"
    pid = st.selectbox(
        "Proyek",
        sorted(ds.projects) + [custom],
        index=sorted(ds.projects).index("project:demo"),
        format_func=lambda k: (
            "Pilih sendiri dari ESCO" if k == custom else ds.projects[k].name
        ),
    )
    custom_reason = ""
    if pid == custom:
        skills = catalog()
        names = Counter(skills.values())
        req = st.multiselect(
            "Kebutuhan wajib ESCO",
            sorted(skills, key=skills.get),
            format_func=lambda s: (
                skills[s] + (" (" + s[-7:] + ")" if names[skills[s]] > 1 else "")
            ),
            key="custom-skills",
        )
        if not req:
            st.info("Pilih minimal satu kompetensi dari katalog TIK.")
            st.stop()
        custom_reason = st.text_area(
            "Alasan memilih kebutuhan", key="reason:" + "|".join(req)
        ).strip()
        if not custom_reason:
            st.caption("Alasan belum dicatat. Anda tetap dapat mencoba simulasi.")
        p = Project(pid, "Proyek pilihan", tuple(req), tuple(sorted(ds.candidates)))
        ds = replace(
            ds,
            projects={**ds.projects, pid: p},
            competencies={**ds.competencies, **{k: skills[k] for k in req}},
        )
    p = ds.projects[pid]
    limit = st.slider("Batas anggota", 1, 4, 4)
    subset = (
        pid == "project:demo"
        and st.radio("Kelompok kandidat", ["Semua kandidat", "A–F sesuai Tabel 2"])
        == "A–F sesuai Tabel 2"
    )
    initial = [c for c in p.eligible if subset and c not in "ABCDEF"]
    chosen = st.multiselect(
        "Kandidat tidak tersedia",
        [c for c in p.eligible if c not in initial],
        key=f"absent:{source}:{pid}:{subset}",
    )
    absent = initial + chosen
    if subset:
        st.caption("Hanya kandidat A sampai F yang tersedia dalam skenario ini.")
    st.subheader("Kebutuhan wajib")
    for s in p.requires:
        st.write("• " + ds.short(s))
    changes = {}
    when = proof = None
    if st.checkbox("Sesuaikan penilaian sintetis", key=f"editing:{source}:{pid}"):
        when = st.datetime_input(
            "Waktu penilaian simulasi", value=datetime.now().replace(microsecond=0)
        ).isoformat()
        proof = (
            st.text_input(
                "Sumber penilaian simulasi", value="Penilaian sintetis pengguna"
            ).strip()
            or None
        )
        changes = {}
        labels = {
            OWNED: "Menguasai",
            DEVELOPING: "Sedang belajar",
            UNKNOWN: "Belum dinilai",
        }
        for s in p.requires:
            with st.expander(ds.short(s)):
                for c in p.eligible:
                    changes[c, s] = st.selectbox(
                        "Kandidat " + c,
                        list(labels),
                        index=list(labels).index(ds.status(c, s)),
                        format_func=labels.get,
                        key=f"{source}:{pid}:{s}:{c}",
                    )
        changes = {k: v for k, v in changes.items() if ds.status(*k) != v}
        ds = replace(ds, assessments={**ds.assessments, **changes})
        st.caption(
            "Perubahan hanya berlaku di sesi ini. Hapus centang untuk kembali ke data awal."
        )
    st.caption(
        "ESCO v1.2.1 · 1.158 kompetensi TIK langsung. Penilaian yang belum ada berstatus belum dinilai."
    )
    with st.expander("Catatan dan ekspor skenario"):
        report = scenario_record(
            ds, p, absent, limit, source, custom_reason, changes, when, proof
        )
        for item in report["requirements"]:
            st.write(item["skill"], "—", item["reason"] or "Belum ada alasan.")
        st.caption(
            "Data awal tidak memuat waktu penilaian. JSON memakai null untuk waktu yang tidak diketahui."
        )
        st.download_button(
            "Unduh skenario JSON",
            json.dumps(report, ensure_ascii=False, indent=2),
            file_name="skenario.json",
            mime="application/json",
        )
    return ds, p, limit, absent
