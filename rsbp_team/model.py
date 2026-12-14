"""Model keputusan: status dukungan, cakupan C, ketahanan W, dan simulasi absen.

Mengikuti Bab IV proposal:
  * H  = jumlah anggota tersedia yang dinilai menguasai kebutuhan s
  * U  = jumlah anggota tersedia yang penilaiannya terhadap s belum diketahui
         (tidak adanya penilaian diperlakukan sebagai belum dinilai)
  * C(p,T) = jumlah kebutuhan didukung / jumlah kebutuhan wajib
  * W(p,T) = nilai C(p, T tanpa m) terkecil untuk seluruh anggota m

Status "developing" (perlu pengembangan) bukan penyedia dan bukan "belum dinilai".
Seluruh bilangan pecahan memakai fractions.Fraction agar nilai seperti 2/3 eksak.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Iterable, Mapping, Sequence

OWNED, DEVELOPING, UNKNOWN = "owned", "developing", "unknown"
VALID_STATUS = frozenset({OWNED, DEVELOPING, UNKNOWN})

MAX_CANDIDATES = 15  # batas prototipe
MAX_TEAM_SIZE = 4  # batas prototipe

# Status dukungan kompetensi (Tabel 3 proposal)
BACKUP = "backup"  # H >= 2
SINGLE = "single"  # H = 1, U = 0
SINGLE_UNCERTAIN = "single_uncertain"  # H = 1, U > 0
UNSUPPORTED = "unsupported"  # H = 0, U = 0
UNCONFIRMED = "unconfirmed"  # H = 0, U > 0

SUPPORT_LABELS = {
    BACKUP: "Memiliki cadangan penyedia tercatat",
    SINGLE: "Penyedia tunggal dalam model yang telah dinilai",
    SINGLE_UNCERTAIN: "Satu penyedia diketahui, kemungkinan cadangan belum dinilai",
    UNSUPPORTED: "Kebutuhan tidak tercakup dalam model",
    UNCONFIRMED: "Cakupan belum dapat dikonfirmasi",
}


class ModelError(ValueError):
    """Masukan atau data tidak valid; pesan dibuat agar dapat langsung ditampilkan."""


def classify(h: int, u: int) -> str:
    """Aturan Tabel 3: status dukungan dari jumlah penyedia H dan belum dinilai U."""
    if h >= 2:
        return BACKUP
    if h == 1:
        return SINGLE if u == 0 else SINGLE_UNCERTAIN
    return UNSUPPORTED if u == 0 else UNCONFIRMED


@dataclass(frozen=True)
class Project:
    id: str
    name: str
    requires: tuple[str, ...]  # URI kompetensi ESCO (kebutuhan wajib)
    eligible: tuple[str, ...]  # kode kandidat yang boleh dipertimbangkan


@dataclass(frozen=True)
class ExampleTeam:
    id: str
    name: str
    project: str
    members: tuple[str, ...]


@dataclass(frozen=True)
class Dataset:
    """Snapshot fakta yang dipakai keputusan. Skenario menyimpan kandidat yang TIDAK tersedia."""

    candidates: Mapping[str, str]  # kode -> nama
    competencies: Mapping[str, str]  # URI -> nama
    assessments: Mapping[tuple[str, str], str]  # (kode, URI) -> status
    projects: Mapping[str, Project]
    teams: Mapping[str, ExampleTeam] = field(default_factory=dict)
    scenarios: Mapping[str, frozenset[str]] = field(
        default_factory=dict
    )  # id -> tidak tersedia
    scenario_names: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for (cand, skill), status in self.assessments.items():
            if cand not in self.candidates:
                raise ModelError(f"Penilaian merujuk kandidat tidak dikenal: {cand}")
            if skill not in self.competencies:
                raise ModelError(f"Penilaian merujuk kompetensi tidak dikenal: {skill}")
            if status not in VALID_STATUS:
                raise ModelError(
                    f"Status penilaian tidak valid untuk {cand}: {status!r}"
                )
        for p in self.projects.values():
            for skill in p.requires:
                if skill not in self.competencies:
                    raise ModelError(
                        f"Proyek {p.id} merujuk kompetensi tidak dikenal: {skill}"
                    )
            for cand in p.eligible:
                if cand not in self.candidates:
                    raise ModelError(
                        f"Proyek {p.id} merujuk kandidat tidak dikenal: {cand}"
                    )
        for sid, absent in self.scenarios.items():
            unknown = set(absent) - set(self.candidates)
            if unknown:
                raise ModelError(
                    f"Skenario {sid} merujuk kandidat tidak dikenal: {sorted(unknown)}"
                )

    # ---- akses fakta -------------------------------------------------
    def status(self, candidate: str, skill: str) -> str:
        """Status penilaian; tidak ada penilaian = belum dinilai."""
        return self.assessments.get((candidate, skill), UNKNOWN)

    def project(self, project_id: str) -> Project:
        try:
            return self.projects[project_id]
        except KeyError:
            raise ModelError(f"Proyek tidak dikenal: {project_id}") from None

    def short(self, skill: str) -> str:
        return self.competencies.get(skill, skill)


# ---------------------------------------------------------------------------
# Validasi masukan
# ---------------------------------------------------------------------------


def validate_project(ds: Dataset, project_id: str) -> Project:
    project = ds.project(project_id)
    if len(set(project.requires)) != len(project.requires):
        raise ModelError("Kebutuhan proyek berulang")
    if not project.requires:
        raise ModelError(
            f"Proyek {project_id} tidak memiliki kebutuhan wajib; cakupan tidak dapat dihitung"
        )
    return project


def validate_members(ds: Dataset, members: Iterable[str]) -> tuple[str, ...]:
    ordered = tuple(dict.fromkeys(members))  # satu orang dihitung satu kali
    unknown = [m for m in ordered if m not in ds.candidates]
    if unknown:
        raise ModelError(f"Kandidat tidak dikenal: {', '.join(unknown)}")
    if len(ordered) > MAX_TEAM_SIZE:
        raise ModelError("Tim tidak boleh melebihi empat anggota")
    return ordered


def validate_limits(max_members: int, pool_size: int | None = None) -> None:
    if type(max_members) is not int or not 1 <= max_members <= MAX_TEAM_SIZE:
        raise ModelError(f"Batas anggota harus bilangan bulat 1 sampai {MAX_TEAM_SIZE}")
    if pool_size is not None and pool_size > MAX_CANDIDATES:
        raise ModelError(
            f"Prototipe dibatasi {MAX_CANDIDATES} kandidat, diterima {pool_size}"
        )


def unavailable_for(
    ds: Dataset, scenario: str | Iterable[str] | None
) -> frozenset[str]:
    """Himpunan kandidat tidak tersedia dari id skenario atau daftar kode langsung."""
    if scenario is None:
        return frozenset()
    if isinstance(scenario, str):
        if scenario not in ds.scenarios:
            raise ModelError(f"Skenario tidak dikenal: {scenario}")
        return frozenset(ds.scenarios[scenario])
    absent = frozenset(scenario)
    unknown = absent - set(ds.candidates)
    if unknown:
        raise ModelError(f"Kandidat tidak dikenal: {', '.join(sorted(unknown))}")
    return absent


# ---------------------------------------------------------------------------
# Evaluasi satu tim pada satu skenario
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RequirementResult:
    skill: str
    name: str
    providers: tuple[str, ...]  # H: tersedia dan dinilai menguasai
    unknown: tuple[str, ...]  # U: tersedia dan belum dinilai
    status: str

    @property
    def supported(self) -> bool:
        return len(self.providers) >= 1

    @property
    def label(self) -> str:
        return SUPPORT_LABELS[self.status]


@dataclass(frozen=True)
class Evaluation:
    project: str
    members: tuple[str, ...]
    unavailable: frozenset[str]
    requirements: tuple[RequirementResult, ...]

    @property
    def required(self) -> int:
        return len(self.requirements)

    @property
    def supported(self) -> int:
        return sum(r.supported for r in self.requirements)

    @property
    def coverage(self) -> Fraction:
        return Fraction(self.supported, self.required)

    @property
    def is_full(self) -> bool:
        return self.supported == self.required

    def with_status(self, *statuses: str) -> tuple[RequirementResult, ...]:
        return tuple(r for r in self.requirements if r.status in statuses)

    @property
    def single_providers(self) -> tuple[RequirementResult, ...]:
        """Kompetensi yang bergantung pada satu penyedia tercatat (H = 1)."""
        return tuple(r for r in self.requirements if len(r.providers) == 1)

    @property
    def unconfirmed(self) -> tuple[RequirementResult, ...]:
        return self.with_status(UNCONFIRMED)

    @property
    def unsupported(self) -> tuple[RequirementResult, ...]:
        return self.with_status(UNSUPPORTED)


def evaluate(
    ds: Dataset,
    project_id: str,
    members: Iterable[str],
    scenario: str | Iterable[str] | None = None,
) -> Evaluation:
    """Hitung H, U, status dukungan, dan cakupan C untuk tim pada skenario."""
    project = validate_project(ds, project_id)
    team = validate_members(ds, members)
    unavailable = unavailable_for(ds, scenario)
    if not set(team).issubset(project.eligible):
        raise ModelError("Anggota tidak memenuhi syarat proyek")
    present = [m for m in team if m not in unavailable]
    results = []
    for skill in project.requires:
        providers = tuple(m for m in present if ds.status(m, skill) == OWNED)
        unknown = tuple(m for m in present if ds.status(m, skill) == UNKNOWN)
        results.append(
            RequirementResult(
                skill,
                ds.short(skill),
                providers,
                unknown,
                classify(len(providers), len(unknown)),
            )
        )
    return Evaluation(project_id, team, unavailable, tuple(results))


# ---------------------------------------------------------------------------
# Ketahanan W dan simulasi ketidakhadiran
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MemberLoss:
    member: str
    coverage: Fraction  # C(p, T tanpa m)
    lost: tuple[RequirementResult, ...]  # didukung sebelumnya, kini tanpa penyedia


@dataclass(frozen=True)
class Resilience:
    w: Fraction
    baseline: Evaluation
    losses: tuple[MemberLoss, ...]

    @property
    def critical_members(self) -> tuple[str, ...]:
        """Anggota yang kepergiannya membuat sebuah kebutuhan kehilangan dukungan."""
        return tuple(l.member for l in self.losses if l.lost)


def resilience(
    ds: Dataset,
    project_id: str,
    members: Iterable[str],
    scenario: str | Iterable[str] | None = None,
) -> Resilience:
    team = validate_members(ds, members)
    base = evaluate(ds, project_id, team, scenario)
    unavailable = base.unavailable
    losses = []
    for m in team:
        remaining = [x for x in team if x != m]
        after = evaluate(ds, project_id, remaining, unavailable)
        lost = tuple(
            b
            for b, a in zip(base.requirements, after.requirements)
            if b.supported and not a.supported
        )
        losses.append(MemberLoss(m, after.coverage, lost))
    w = min((l.coverage for l in losses), default=Fraction(0))
    return Resilience(w, base, tuple(losses))


@dataclass(frozen=True)
class Replacement:
    candidate: str
    recovered: tuple[str, ...]  # nama kebutuhan yang dipulihkan
    remaining: tuple[str, ...]  # nama kebutuhan yang tetap tanpa dukungan


@dataclass(frozen=True)
class AbsenceReport:
    absent: str
    before: Evaluation
    after: Evaluation
    lost: tuple[RequirementResult, ...]
    full_replacements: tuple[Replacement, ...]
    partial_replacements: tuple[Replacement, ...]
    note: str

    @property
    def no_single_replacement(self) -> bool:
        return bool(self.lost) and not self.full_replacements


def simulate_absence(
    ds: Dataset,
    project_id: str,
    members: Iterable[str],
    absent: str,
    scenario: str | Iterable[str] | None = None,
    max_members: int = MAX_TEAM_SIZE,
) -> AbsenceReport:
    """Keluarkan satu anggota, hitung ulang status, dan periksa kandidat pengganti.

    Pengganti penuh: tersedia, belum jadi anggota, memenuhi syarat proyek, dan memulihkan
    seluruh kebutuhan yang kehilangan dukungan tanpa melampaui batas anggota. Pengganti
    parsial hanya memulihkan sebagian kebutuhan tersebut.
    """
    project = validate_project(ds, project_id)
    validate_limits(max_members)
    team = validate_members(ds, members)
    if absent not in team:
        raise ModelError(f"{absent} bukan anggota tim {', '.join(team)}")
    unavailable = unavailable_for(ds, scenario)
    if len(team) > max_members:
        raise ModelError(f"Tim melampaui batas {max_members} anggota")
    if absent in unavailable:
        raise ModelError(f"{absent} sudah tidak tersedia pada kondisi awal")
    before = evaluate(ds, project_id, team, unavailable)
    after = evaluate(ds, project_id, team, unavailable | {absent})
    lost = tuple(
        b
        for b, a in zip(before.requirements, after.requirements)
        if b.supported and not a.supported
    )
    if not lost:
        return AbsenceReport(
            absent,
            before,
            after,
            lost,
            (),
            (),
            "Tidak ada kebutuhan yang kehilangan dukungan; pengganti tidak diperlukan.",
        )
    pool = [
        c
        for c in project.eligible
        if c not in team and c not in unavailable and c != absent
    ]
    full, partial = [], []
    for cand in pool:
        recovered = tuple(r.name for r in lost if ds.status(cand, r.skill) == OWNED)
        if not recovered:
            continue
        remaining = tuple(r.name for r in lost if r.name not in recovered)
        rep = Replacement(cand, recovered, remaining)
        (full if not remaining else partial).append(rep)
    partial.sort(key=lambda r: (len(r.remaining), r.candidate))
    note = (
        "Tidak ada pengganti tunggal yang memenuhi kondisi."
        if not full
        else f"{len(full)} pengganti penuh tersedia."
    )
    return AbsenceReport(
        absent,
        before,
        after,
        lost,
        tuple(sorted(full, key=lambda r: r.candidate)),
        tuple(partial),
        note,
    )


# ---------------------------------------------------------------------------
# Penjelasan berbasis fakta
# ---------------------------------------------------------------------------


def explain(ds: Dataset, ev: Evaluation) -> list[str]:
    """Jalur bukti per kebutuhan: penyedia, belum dinilai, dan status dukungan."""
    lines = [
        f"Proyek {ev.project}, anggota {', '.join(ev.members)}, absen {', '.join(sorted(ev.unavailable)) or 'tidak ada'}"
    ]
    if ev.unavailable & set(ev.members):
        lines.append(
            "Anggota tidak tersedia pada skenario ini: "
            + ", ".join(sorted(ev.unavailable & set(ev.members)))
        )
    for r in ev.requirements:
        prov = ", ".join(r.providers) or "tidak ada"
        unk = ", ".join(r.unknown) or "tidak ada"
        lines.append(
            f"{r.name}: penyedia terkonfirmasi [{prov}] (H={len(r.providers)}), "
            f"belum dinilai [{unk}] (U={len(r.unknown)}) -> {r.label}."
        )
        lines.append(
            r.skill
            + " | "
            + ", ".join(f"{c}={ds.status(c, r.skill)}" for c in ev.members)
        )
    if ev.is_full:
        lines.append(f"Cakupan tercatat penuh: {ev.supported}/{ev.required}.")
    else:
        lines.append(
            f"Cakupan tercatat {ev.supported}/{ev.required}; "
            f"{len(ev.unconfirmed)} kebutuhan belum dapat dikonfirmasi, "
            f"{len(ev.unsupported)} tidak tercakup dalam model."
        )
    lines.append(
        "Cakupan tercatat tidak mengukur kedalaman penguasaan atau kapasitas waktu."
    )
    return lines
