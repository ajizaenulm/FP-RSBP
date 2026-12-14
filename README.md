# FP-RSBP — Sistem Pendukung Pembentukan Tim Proyek & Analisis Ketahanan Kompetensi

Final Project Mata Kuliah **Rekayasa Sistem Berbasis Pengetahuan (RSBP)**  
Departemen Teknik Informatika, FTEIC — Institut Teknologi Sepuluh Nopember (2026)  
**Dosen Pengajar:** Adhatus Solichah Ahmadiyah, Ir., S.Kom., M.Sc.

## Anggota Kelompok I

| Nama Mahasiswa | NRP |
| :--- | :--- |
| **Achmad Hasan Al Fikri** | `5025231052` |
| **Aji Zaenul Musthofa** | `5025241065` |
| **Arya Rangga Putra Pratama** | `5025241072` |
| **Hajendra Herlambang** | `5025241101` |

> **Ringkasan Pembagian Tugas (2 Kolom per Step RSBP):** [JOBDESC.md](JOBDESC.md)  
> **Hasil Evaluasi Lengkap:** [docs/EVALUASI.md](docs/EVALUASI.md) · **Tangkapan Layar Bukti:** [docs/bukti](docs/bukti) · **Validasi Ontologi:** [ontology/VALIDASI.md](ontology/VALIDASI.md)

---

## Struktur Repositori

```text
FP-RSBP/
├── ESCO dataset - v1.2.1 - classification - en - csv/  # 19 CSV mentah resmi ESCO v1.2.1
├── RSBP_ALL_IN_ONE.cypher                              # Skrip impor Neo4j 5.26 (1.879 simpul, 10.769 relasi)
├── app.py                                              # Titik masuk cepat Streamlit
├── requirements.txt                                    # Dependensi Python 3.12
├── .env.example                                        # Template kredensial Neo4j lokal
├── JOBDESC.md                                          # Pembagian tugas aktual per Step RSBP
├── data/
│   ├── clean/                                          # CSV bersih ICT (97 pekerjaan, 1.158 kompetensi, 25 duplikat, kamus data)
│   ├── synthetic/                                      # Data sintetis terpisah (15 kandidat, 75 penilaian, 3 proyek, 8 tim, 16 skenario)
│   └── snapshot.json                                   # Snapshot lokal untuk demo tanpa server
├── ontology/                                           # Ontologi OWL 2 & Turtle, builder, validasi HermiT/SWRL, pemetaan OWL-Neo4j
├── neo4j/queries/                                      # 8 kueri Cypher berparameter dan cek integritas
├── rsbp_team/                                          # Inti model, enumerasi eksak 1.940 kombinasi, dan CLI
├── src/                                                # Kontrak schemas.py, audit data, loader/klien Neo4j, aturan, simulasi, evaluasi jaringan
├── ui/                                                 # Aplikasi Streamlit (Rekomendasi, Evaluasi & Graf, Simulasi Absensi)
├── scripts/                                            # Skrip evaluasi, benchmark, ekspor snapshot, dan validasi ontologi
├── docs/                                               # Hasil evaluasi, benchmark, log Neo4j/HermiT/pytest, dan tangkapan layar bukti
└── tests/                                              # 72 pengujian otomatis (30 kasus acuan, integrasi, jaringan, state hygiene)
```

---

## Menjalankan Aplikasi Lengkap

Gunakan Python 3.12. Jalankan perintah berikut dari folder akar repositori (contoh memakai PowerShell Windows):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run ui/app.py
```

Di Linux atau macOS gunakan `python3.12 -m venv .venv` lalu `source .venv/bin/activate`, kemudian jalankan `python -m pip install -r requirements.txt`, `python -m pytest -q`, dan `python -m streamlit run ui/app.py`.

### Demo Tanpa Server (Snapshot JSON)

1. Jalankan `python -m streamlit run ui/app.py` (atau `app.py`) lalu buka alamat lokal yang muncul. Mode **Snapshot JSON** sudah memuat seluruh fakta untuk demonstrasi.
2. Pilih **Prototipe aplikasi data**, batas empat anggota, dan **A–F sesuai Tabel 2**. Mode **Tim ringkas** menampilkan D dan E (`C = 1`, `W = 2/3`), sedangkan mode **Tim tahan gangguan** menampilkan D, E, dan F (`C = 1`, `W = 1`). Kembalikan ke **Semua kandidat** untuk membandingkan seluruh 1.940 kombinasi.
3. Pada tab **Evaluasi dan graf**, periksa matriks status lima kategori, graf bipartit dukungan, derajat simpul, dan jejak bukti.
4. Pada tab **Simulasi absensi**, uji E absen dari tim D dan E: Python kehilangan penyedia dan cakupan turun ke 2/3, sementara kandidat pengganti penuh (A, F, H, M, N) ditampilkan. Ulangi pada tim D, E, dan F untuk melihat cakupan tetap 3/3.
5. Uji kasus multi-kehilangan pada tim A dan D dengan D absen: B memulihkan SQL saja (parsial), L atau N memulihkan SQL dan pengujian (penuh), dan jika L serta N tidak tersedia sejak awal maka tidak ada pengganti penuh tunggal.
6. Pilih kompetensi sendiri dari katalog ESCO, catat alasannya, dan sesuaikan penilaian sintetis. Panel **Catatan dan ekspor skenario** menyimpan salinan JSON lokal tanpa mengubah basis data Neo4j.

### Neo4j, Ontologi, dan Pengujian

Salin `.env.example` ke `.env` untuk konfigurasi Neo4j lokal (jangan pernah commit `.env`). Gunakan Neo4j Community 5.26 pada basis data kosong khusus proyek, lalu pilih satu jalur impor:

- `python -m src.neo4j_loader --import-empty` menjalankan skrip `RSBP_ALL_IN_ONE.cypher` lengkap.
- `python -m src.neo4j_loader --import-csv` memuat CSV bersih dan sintetis dengan pemeriksaan kesesuaian sebelum impor.
- `python -m src.neo4j_loader` memverifikasi basis data yang sudah diimpor tanpa menulis ulang isinya.

Untuk memeriksa OWL, Turtle, reasoner HermiT, dan aturan SWRL (memerlukan Java 21 di `PATH`), jalankan `python scripts/validate_ontology.py`. Panduan rinci tersedia di [ontology/VALIDASI.md](ontology/VALIDASI.md) dan [neo4j/queries/README.md](neo4j/queries/README.md).

```bash
python -m pytest -q
python -m scripts.evaluate_project
python scripts/benchmark.py --repeat 30 --out docs/benchmark.md
python -m rsbp_team search --project project:demo --mode resilient
```

Perintah regenerasi berikut dijalankan secara berurutan hanya bila berkas sumber diubah:

```bash
python scripts/export_snapshot.py RSBP_ALL_IN_ONE.cypher data/snapshot.json
python -m src.data_audit "ESCO dataset - v1.2.1 - classification - en - csv"
python ontology/build_ontology.py
python scripts/validate_ontology.py
```

### Ringkasan Bukti dan Arsitektur Modul

- [Hasil evaluasi](docs/EVALUASI.md) · [Benchmark waktu](docs/benchmark.md) · [Tangkapan layar](docs/bukti) · [Kamus dan asal data](data/clean/data_dictionary.md) · [Pengujian](tests/README.md)
- Modul `rsbp_team/` memuat model keputusan, enumerasi eksak 1.940 kombinasi, dan CLI.
- Modul `src/` memuat kontrak bersama `schemas.py`, audit data ESCO, loader/klien Neo4j, aturan dukungan, simulasi ketidakhadiran (`simulation.py`), evaluasi jaringan subgraf aktif (`network_eval.py`), dan generator penjelasan (`explainer.py`).
- Seluruh 72 pengujian otomatis (`pytest`) memverifikasi integritas 1.879 simpul & 10.769 relasi, kesesuaian lintas jalur Neo4j–Python–HermiT, 30 kasus acuan (90/90 prediksi), *state hygiene*, dan antarmuka Streamlit.
