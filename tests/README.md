# Folder Pengujian & Evaluasi

Jalankan seluruh 72 pengujian otomatis dari akar repositori dengan:

```bash
python -m pytest -q
```

## Cakupan Berkas Pengujian

- `tests/test_network_eval.py` — Verifikasi 1.879 simpul & 10.769 relasi, 9 cek integritas, ekspor `data/synthetic/`, simulasi ketidakhadiran & kandidat pengganti (`full`/`partial`/`none`), serta evaluasi struktur subgraf aktif (`src/simulation.py`, `src/network_eval.py`).
- `tests/test_reference_cases.py` — Pengujian kasus proposal, klasifikasi status H/U, kandidat pengganti, batas masukan, dan pembanding independen untuk seluruh 1.940 kombinasi.
- `tests/test_integration.py` — Pengujian integrasi antarmuka Streamlit, validasi, kontrak modul, serta 30 kasus acuan pada `tests/golden.csv` (90 keputusan dengan label `B`, `S`, `P`, `?`, `X`).
- `tests/test_independent_and_hygiene.py` — Perbandingan konsistensi dua jalur penilaian untuk 128 konteks, pengujian ekspor skenario, dan pemeriksaan *state hygiene* pada antarmuka.

Pengukuran waktu pencarian dan laporan evaluasi lengkap dijalankan melalui `scripts/benchmark.py` serta `scripts/evaluate_project.py`.
