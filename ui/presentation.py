"""Bahasa antarmuka. Nama ilustratif tidak mengganti kode di OWL atau Neo4j."""

from dataclasses import dataclass
from html import escape
import streamlit as st
from rsbp_team.model import Dataset, Project

PEOPLE = dict(
    zip(
        "ABCDEFGHIJKLMNO",
        "Andi Budi Citra Dimas Eka Farhan Gita Hani Intan Joko Karin Laila Maya Nanda Oki".split(),
    )
)
DEMO = "project:demo"
CUSTOM = "project:custom"
PROJECTS = {
    DEMO: "Sistem informasi perpustakaan",
    "project:automation": "Pengujian otomatis aplikasi data",
    "project:data_model": "Pemodelan dan pengujian data",
    CUSTOM: "Pilih keahlian dari katalog ESCO",
}
SKILLS = {
    "Python (computer programming)": "Python",
    "SQL": "SQL",
    "execute software tests": "Pengujian aplikasi",
    "create data models": "Pemodelan data",
    "develop automated software tests": "Pengujian otomatis",
}
TASKS = {
    "Python": "Membuat fitur peminjaman buku",
    "SQL": "Mencatat buku dan transaksi",
    "Pengujian aplikasi": "Menguji batas waktu peminjaman",
}
STATES = {
    "owned": "Menguasai",
    "developing": "Sedang belajar",
    "unknown": "Belum dinilai",
}
STATUS = {
    "backup": "Ada cadangan",
    "single": "Hanya satu orang",
    "single_uncertain": "Satu orang, calon cadangan belum dinilai",
    "unsupported": "Belum terpenuhi",
    "unconfirmed": "Perlu penilaian",
}


@dataclass
class Scenario:
    ds: Dataset
    project: Project
    limit: int
    blocked: tuple[str, ...]
    record: dict

    @property
    def pool(self):
        return tuple(c for c in self.project.eligible if c not in self.blocked)

    @property
    def pid(self):
        return self.project.id


def name(code):
    return PEOPLE.get(code, code)


def person(code):
    return f"{name(code)} ({code})"


def names(codes):
    return ", ".join(map(name, codes)) or "—"


def skill(label):
    return SKILLS.get(label, label)


def skills(labels):
    return ", ".join(map(skill, labels)) or "—"


def pct(value):
    return f"{float(value)*100:.2f}".rstrip("0").rstrip(".").replace(".", ",") + "%"


def count(n):
    return f"{n:,}".replace(",", ".")


def tasks(label, pid):
    return TASKS.get(skill(label), skill(label)) if pid == DEMO else skill(label)


def table(headers, rows):
    """Tabel berukuran sesuai isi, tetap bisa digulir pada layar kecil."""
    head = "".join(f"<th scope='col'>{escape(str(s))}</th>" for s in headers)

    def cell(v):
        mood = "yes" if v == "Menguasai" else "none" if v == "—" else ""
        return f"<td class='{mood}'>{escape(str(v))}</td>"

    body = "".join("<tr>" + "".join(cell(s) for s in row) + "</tr>" for row in rows)
    st.html(
        f"<div class='matrix'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def notice(title, detail, warn=False):
    tone = "risk" if warn else "ok"
    st.html(
        f"<div class='tip {tone}'><strong>{escape(title)}</strong>{escape(detail)}</div>"
    )


def go(stage, choice=None):
    st.session_state.stage = stage
    if choice is not None:
        st.session_state.team_choice = choice


def reset():
    for key in list(st.session_state):
        del st.session_state[key]


def heading(step, title, detail):
    st.html(
        f"<div class='overline'>LANGKAH {step} DARI 3</div><h1 class='question'>{escape(title)}</h1><div class='lead'>{escape(detail)}</div>"
    )
