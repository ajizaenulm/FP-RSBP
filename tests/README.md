# Folder Pengujian & Evaluasi (Step 6)

Pembagian file pengujian agar tidak saling konflik:
- **`dev/achmad`** → `tests/test_data_and_perf.py` (Validasi integritas data impor + benchmark performa hingga 15 kandidat)
- **`dev/arya`** → `tests/test_golden_30_cases.py` & `tests/golden_cases.json` (~30 kasus acuan + perhitungan Precision & Recall)
- **`dev/aji`** → `tests/test_network_eval.py` (Verifikasi evaluasi struktur jaringan: jumlah node/relasi, degree subgraf, connected components)
- **`dev/hajendra`** → `tests/test_independent_and_hygiene.py` (Verifikasi independen $C(p,T)$ & $W(p,T)$, kelengkapan jalur bukti, dan *state hygiene*)
