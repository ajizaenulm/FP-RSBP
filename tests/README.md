# Folder Pengujian & Evaluasi (Step 6)

Pembagian file pengujian agar tidak saling konflik:
- **`dev/achmad`** → `tests/test_data_and_perf.py` (Validasi integritas data impor + benchmark performa hingga 15 kandidat)
- **`dev/arya`** → `tests/test_golden_30_cases.py` & `tests/golden_cases.json` (~30 kasus acuan + perhitungan Precision & Recall)
- **`dev/aji`** → `tests/test_network_eval.py` (Verifikasi evaluasi struktur jaringan: jumlah node/relasi, degree subgraf, connected components)
- **`dev/hajendra`** → `tests/test_independent_and_hygiene.py` (Verifikasi independen $C(p,T)$ & $W(p,T)$, kelengkapan jalur bukti, dan *state hygiene*)

## Pengujian integrasi

Jalankan `python -m pytest -q` dari akar repo. Peta tugas di atas adalah rancangan awal. Implementasi memakai berkas berikut.

- test_network_eval.py tetap menguji implementasi Aji.
- test_reference_cases.py memeriksa kasus proposal, status H/U, pengganti, batas masukan, serta pembanding independen untuk semua 1.940 kombinasi.
- test_integration.py mencakup antarmuka, validasi, kontrak modul dan 30 kasus di golden.csv. Label B, S, P, ?, X berturut-turut berarti cadangan, penyedia tunggal, penyedia tunggal dengan calon cadangan belum dinilai, belum terkonfirmasi dan tidak tercakup.
- test_independent_and_hygiene.py membandingkan dua jalur penilaian untuk 128 konteks, menguji ekspor dan memastikan tampilan kembali ke keadaan awal.
- scripts/benchmark.py mengukur waktu. scripts/evaluate_project.py menulis metrik, prediksi per keputusan dan evaluasi graf. Pengujian HermiT dan basis data punya perintah tersendiri di README utama.

Validasi pengguna dan tinjauan silang kelompok harus dicatat setelah benar-benar dilakukan.
