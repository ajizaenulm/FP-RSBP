"""Step 4 — Modul simulasi ketidakhadiran anggota dan pencarian kandidat pengganti.

Branch : dev/aji
Owner  : Aji Zaenul Musthofa (5025241065)
Acuan  : Proposal Bab 4.2-4.4 & kontrak data src/schemas.py

Aturan batas anggota pada simulasi ketidakhadiran:
Anggota m yang dinyatakan absen digantikan posisinya oleh kandidat pengganti c,
sehingga komposisi pemulihan adalah (T \\ {m}) U {c} dengan ukuran |T| <= max_team_size.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from src.schemas import (
    AbsenceImpact,
    AssessmentStatus,
    CandidateProfile,
    CompetencySupport,
    ProjectSnapshot,
    ReplacementOption,
    ReplacementType,
    SupportStatus,
    TeamEvaluation,
)

VALID_ASSESSMENT_STATUSES: frozenset[str] = frozenset({"owned", "developing", "unknown"})


def classify_support_status(h_count: int, u_count: int) -> SupportStatus:
    """Klasifikasikan status dukungan kompetensi sesuai Tabel 3 Proposal Bab 4.2."""
    if h_count < 0 or u_count < 0:
        raise ValueError("Jumlah H dan U tidak boleh negatif.")
    if h_count >= 2:
        return "backed_up"
    if h_count == 1 and u_count == 0:
        return "single_provider"
    if h_count == 1 and u_count > 0:
        return "single_provider_unconfirmed_backup"
    if h_count == 0 and u_count == 0:
        return "unsupported"
    return "unconfirmed"


def _validate_snapshot(snapshot: ProjectSnapshot) -> dict[str, CandidateProfile]:
    if not snapshot.required_competencies:
        raise ValueError("Proyek tidak memiliki kompetensi wajib; evaluasi ditolak.")
    if snapshot.max_team_size < 1:
        raise ValueError(f"Batas anggota tidak valid: {snapshot.max_team_size}.")

    by_code: dict[str, CandidateProfile] = {}
    seen_ids: set[str] = set()
    for cand in snapshot.candidates:
        if cand.code in by_code or cand.id in seen_ids:
            raise ValueError(f"Duplikasi identitas kandidat pada snapshot: {cand.code} ({cand.id}).")
        for skill_id, status in cand.assessments.items():
            if status not in VALID_ASSESSMENT_STATUSES:
                raise ValueError(
                    f"Status penilaian tidak valid untuk {cand.code} pada {skill_id}: {status!r}."
                )
        by_code[cand.code] = cand
        seen_ids.add(cand.id)
    return by_code


def _resolve_team_members(
    candidates_by_code: dict[str, CandidateProfile],
    team_members: Sequence[str],
) -> tuple[str, ...]:
    if not team_members:
        raise ValueError("Tim tidak boleh kosong.")
    unique_codes: list[str] = []
    seen: set[str] = set()
    for code in team_members:
        if code not in candidates_by_code:
            raise ValueError(f"Kandidat tidak dikenal dalam skenario: {code!r}.")
        if code not in seen:
            unique_codes.append(code)
            seen.add(code)
    return tuple(unique_codes)


def evaluate_competency_support(
    snapshot: ProjectSnapshot,
    team_members: Sequence[str],
    excluded_codes: Iterable[str] = (),
) -> list[CompetencySupport]:
    """Hitung H, U, dan status Tabel 3 untuk setiap kompetensi wajib proyek.

    Perbedaan penyedia diperiksa berdasarkan identitas kandidat unik (`CandidateProfile.id`).
    Ketiadaan penilaian pada pasangan (kandidat, kompetensi) diperlakukan sebagai `unknown` (U).
    """
    candidates_by_code = _validate_snapshot(snapshot)
    members = _resolve_team_members(candidates_by_code, team_members)
    excluded = set(excluded_codes)

    results: list[CompetencySupport] = []
    for comp in sorted(snapshot.required_competencies, key=lambda item: item.name.lower()):
        providers: list[str] = []
        unknown_candidates: list[str] = []
        developing_candidates: list[str] = []
        unavailable_candidates: list[str] = []

        seen_provider_ids: set[str] = set()
        for code in sorted(members):
            cand = candidates_by_code[code]
            if code in excluded or not cand.available:
                unavailable_candidates.append(code)
                continue

            status: AssessmentStatus | None = cand.assessments.get(comp.id)
            if status == "owned":
                if cand.id not in seen_provider_ids:
                    providers.append(code)
                    seen_provider_ids.add(cand.id)
            elif status == "developing":
                developing_candidates.append(code)
            else:
                unknown_candidates.append(code)

        h_count = len(providers)
        u_count = len(unknown_candidates)
        support_status = classify_support_status(h_count, u_count)

        results.append(
            CompetencySupport(
                competency_id=comp.id,
                competency_name=comp.name,
                providers=providers,
                unknown_candidates=unknown_candidates,
                developing_candidates=developing_candidates,
                unavailable_candidates=unavailable_candidates,
                h_count=h_count,
                u_count=u_count,
                status=support_status,
                single_provider=(h_count == 1),
            )
        )
    return results


def compute_coverage(supports: Sequence[CompetencySupport]) -> float:
    """Hitung rasio cakupan tercatat C(p, T) = jumlah kebutuhan didukung / jumlah wajib."""
    if not supports:
        raise ValueError("Daftar dukungan kompetensi kosong.")
    supported = sum(1 for item in supports if item.h_count > 0)
    return supported / len(supports)


def evaluate_team(
    snapshot: ProjectSnapshot,
    team_members: Sequence[str],
) -> TeamEvaluation:
    """Evaluasi lengkap satu tim: C(p, T), W(p, T), dan rincian dukungan per kompetensi."""
    candidates_by_code = _validate_snapshot(snapshot)
    members = _resolve_team_members(candidates_by_code, team_members)
    supports = evaluate_competency_support(snapshot, members)

    required_count = len(supports)
    supported_count = sum(1 for s in supports if s.h_count > 0)
    unconfirmed_count = sum(1 for s in supports if s.h_count == 0 and s.u_count > 0)
    unsupported_count = sum(1 for s in supports if s.h_count == 0 and s.u_count == 0)
    single_provider_count = sum(1 for s in supports if s.h_count == 1)
    coverage = supported_count / required_count

    if len(members) <= 1:
        resilience_w = 0.0
    else:
        loss_coverages = [
            compute_coverage(evaluate_competency_support(snapshot, members, excluded_codes={m}))
            for m in members
        ]
        resilience_w = min(loss_coverages)

    return TeamEvaluation(
        members=members,
        required_count=required_count,
        supported_count=supported_count,
        unconfirmed_count=unconfirmed_count,
        unsupported_count=unsupported_count,
        single_provider_count=single_provider_count,
        coverage=coverage,
        resilience_w=resilience_w,
        supports=supports,
        is_full_coverage=(supported_count == required_count),
    )


def find_replacements(
    snapshot: ProjectSnapshot,
    team_members: Sequence[str],
    absent_code: str,
    lost_competencies: Sequence[tuple[str, str]],
) -> list[ReplacementOption]:
    """Cari kandidat pengganti di luar tim untuk kompetensi yang kehilangan dukungan.

    Aturan posisi pengganti: tim pemulihan adalah `(T \\ {absent_code}) U {c}`,
    sehingga harus memenuhi `len(T \\ {absent_code}) + 1 <= snapshot.max_team_size`.
    """
    candidates_by_code = _validate_snapshot(snapshot)
    members = _resolve_team_members(candidates_by_code, team_members)
    if absent_code not in members:
        raise ValueError(f"Anggota {absent_code!r} bukan anggota tim {members}.")

    if not lost_competencies:
        return []

    lost_names = [name for _, name in lost_competencies]
    remaining_size = len(members) - 1
    if remaining_size + 1 > snapshot.max_team_size:
        return [
            ReplacementOption(
                candidate_code="",
                replacement_type="none",
                recovered_competencies=[],
                remaining_unsupported=lost_names,
            )
        ]

    member_set = set(members)
    options: list[ReplacementOption] = []
    for cand in sorted(snapshot.candidates, key=lambda item: item.code):
        if cand.code in member_set or not cand.available:
            continue

        recovered = [
            name for comp_id, name in lost_competencies if cand.assessments.get(comp_id) == "owned"
        ]
        if not recovered:
            continue

        remaining = [
            name for comp_id, name in lost_competencies if cand.assessments.get(comp_id) != "owned"
        ]
        rep_type: ReplacementType = "full" if not remaining else "partial"
        options.append(
            ReplacementOption(
                candidate_code=cand.code,
                replacement_type=rep_type,
                recovered_competencies=recovered,
                remaining_unsupported=remaining,
            )
        )

    if not options:
        return [
            ReplacementOption(
                candidate_code="",
                replacement_type="none",
                recovered_competencies=[],
                remaining_unsupported=lost_names,
            )
        ]

    type_rank = {"full": 0, "partial": 1, "none": 2}
    options.sort(
        key=lambda opt: (
            type_rank[opt.replacement_type],
            -len(opt.recovered_competencies),
            opt.candidate_code,
        )
    )
    return options


def simulate_absence(
    snapshot: ProjectSnapshot,
    team_members: Sequence[str],
    absent_code: str,
) -> AbsenceImpact:
    """Simulasikan ketidakhadiran satu anggota `absent_code` pada tim dan skenario aktif."""
    candidates_by_code = _validate_snapshot(snapshot)
    members = _resolve_team_members(candidates_by_code, team_members)
    if absent_code not in members:
        raise ValueError(f"Anggota {absent_code!r} bukan anggota tim {members}.")

    supports_before = evaluate_competency_support(snapshot, members)
    supports_after = evaluate_competency_support(snapshot, members, excluded_codes={absent_code})

    coverage_before = compute_coverage(supports_before)
    coverage_after = compute_coverage(supports_after)

    lost_pairs: list[tuple[str, str]] = [
        (after.competency_id, after.competency_name)
        for before, after in zip(supports_before, supports_after)
        if before.h_count > 0 and after.h_count == 0
    ]

    replacements = find_replacements(snapshot, members, absent_code, lost_pairs)
    return AbsenceImpact(
        absent_code=absent_code,
        coverage_before=coverage_before,
        coverage_after=coverage_after,
        newly_unsupported=[name for _, name in lost_pairs],
        replacements=replacements,
    )


def evaluate_all_member_losses(
    snapshot: ProjectSnapshot,
    team_members: Sequence[str],
) -> list[AbsenceImpact]:
    """Evaluasi dampak ketidakhadiran setiap anggota tim satu per satu (setara Blok 73 Cypher)."""
    candidates_by_code = _validate_snapshot(snapshot)
    members = _resolve_team_members(candidates_by_code, team_members)
    return [simulate_absence(snapshot, members, code) for code in sorted(members)]
