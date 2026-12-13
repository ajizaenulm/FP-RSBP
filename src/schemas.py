"""Kontrak struktur data bersama (shared schemas) untuk seluruh modul Python & Streamlit.

PENTING:
File ini berada di branch `main` sebagai kontrak bersama agar keempat anggota
dapat mengerjakan Step 4 (backend) dan Step 5 (Streamlit) secara paralel tanpa
saling menunggu. Perubahan kontrak di sini wajib didiskusikan & di-PR ke `main`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

AssessmentStatus = Literal["owned", "developing", "unknown"]

# Sesuai Tabel 3 Proposal Bab 4.2:
# - backed_up: H >= 2 (Memiliki cadangan penyedia tercatat)
# - single_provider: H == 1 dan U == 0 (Penyedia tunggal dalam model yang telah dinilai)
# - single_provider_unconfirmed_backup: H == 1 dan U > 0 (Satu penyedia diketahui, kemungkinan cadangan belum dinilai)
# - unsupported: H == 0 dan U == 0 (Kebutuhan tidak tercakup dalam model)
# - unconfirmed: H == 0 dan U > 0 (Cakupan belum dapat dikonfirmasi)
SupportStatus = Literal[
    "backed_up",
    "single_provider",
    "single_provider_unconfirmed_backup",
    "unsupported",
    "unconfirmed",
]

ReplacementType = Literal["full", "partial", "none"]


@dataclass(frozen=True)
class CompetencyRef:
    """Referensi kompetensi ESCO v1.2.1."""

    id: str  # URI resmi ESCO, mis. http://data.europa.eu/esco/skill/...
    name: str
    skill_type: str = ""
    direct_ict: bool = True


@dataclass(frozen=True)
class CandidateProfile:
    """Profil kandidat sintetis beserta ketersediaan pada satu skenario."""

    id: str  # mis. "candidate:A"
    code: str  # mis. "A"
    name: str  # mis. "Kandidat A"
    available: bool
    assessments: dict[str, AssessmentStatus] = field(default_factory=dict)
    synthetic: bool = True


@dataclass(frozen=True)
class ProjectSnapshot:
    """Snapshot konsisten dari Neo4j untuk satu proyek dan satu skenario."""

    project_id: str
    project_name: str
    scenario_id: str
    scenario_name: str
    required_competencies: list[CompetencyRef]
    candidates: list[CandidateProfile]
    max_team_size: int = 4


@dataclass(frozen=True)
class CompetencySupport:
    """Hasil evaluasi aturan Tabel 3 untuk satu kompetensi wajib pada satu tim."""

    competency_id: str
    competency_name: str
    providers: list[str]  # kode kandidat tersedia dengan status 'owned' (H)
    unknown_candidates: list[str]  # kode kandidat tersedia tanpa penilaian / 'unknown' (U)
    developing_candidates: list[str]
    unavailable_candidates: list[str]
    h_count: int
    u_count: int
    status: SupportStatus
    single_provider: bool


@dataclass(frozen=True)
class TeamEvaluation:
    """Hasil evaluasi lengkap satu kombinasi tim."""

    members: tuple[str, ...]  # tuple kode kandidat, mis. ("D", "E")
    required_count: int
    supported_count: int
    unconfirmed_count: int
    unsupported_count: int
    single_provider_count: int
    coverage: float  # C(p, T)
    resilience_w: float  # W(p, T) = min_m C(p, T \ {m})
    supports: list[CompetencySupport] = field(default_factory=list)
    is_full_coverage: bool = False


@dataclass(frozen=True)
class ReplacementOption:
    """Kandidat pengganti di luar tim saat simulasi ketidakhadiran."""

    candidate_code: str
    replacement_type: ReplacementType
    recovered_competencies: list[str]
    remaining_unsupported: list[str]


@dataclass(frozen=True)
class AbsenceImpact:
    """Dampak ketidakhadiran satu anggota m pada suatu tim & skenario."""

    absent_code: str
    coverage_before: float
    coverage_after: float
    newly_unsupported: list[str]
    replacements: list[ReplacementOption] = field(default_factory=list)


@dataclass(frozen=True)
class ExplanationReport:
    """Penjelasan berbasis bukti untuk rekomendasi tim atau simulasi."""

    scenario_id: str
    team_members: list[str]
    summary: str
    evidence_items: list[dict[str, Any]] = field(default_factory=list)
    data_completeness_notes: list[str] = field(default_factory=list)
