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

## Keputusan yang dibantu aplikasi

Perpustakaan akan membuka layanan peminjaman daring. Dimas menguasai SQL dan pengujian. Eka menguasai Python dan SQL. Keduanya dapat memenuhi tiga kebutuhan awal. **Jika Eka sakit, siapa yang dapat melanjutkan fitur peminjaman?**

| Kondisi | Anggota aktif | Keahlian yang tersedia |
|---|---|---|
| Tim awal | Dimas, Eka | Python, SQL, pengujian · 3/3 |
| Eka absen | Dimas | SQL, pengujian · 2/3 |
| Farhan menggantikan Eka | Dimas, Farhan | Python, SQL, pengujian · 3/3 |
| Farhan sudah menjadi anggota saat Eka absen | Dimas, Farhan | Ketiganya tetap tersedia tanpa pengganti · 3/3 |

Angka **66,67%** berarti dua dari tiga keahlian masih tersedia. Angka ini tidak menyatakan persentase pekerjaan selesai. Nama orang dan contoh perpustakaan bersifat ilustratif. Kode kandidat A–O dan pengenal proyek `project:demo` tetap sama di CSV, OWL, JSON, dan Neo4j.

**[Laporan akhir (PDF)](docs/Laporan_FP_RSBP_Final.pdf)** · [Evaluasi](docs/EVALUASI.md) · [Bukti antarmuka](docs/bukti) · [Pembagian tugas](JOBDESC.md)

![Hasil simulasi sebelum absen, sesudah absen, dan sesudah memilih pengganti](docs/bukti/pulih.png)

## Menjalankan Streamlit

**Windows** — Ekstrak seluruh ZIP atau buka hasil klon. Klik dua kali **Jalankan-Streamlit.bat** di folder yang berisi `requirements.txt`. Peluncur memakai lingkungan `.venv` atau `%USERPROFILE%\rsbp-env`. Jika belum tersedia, peluncur mencoba membuat lingkungan Python. Pemasangan pertama memerlukan internet. Gunakan Python 3.12.

**PowerShell** — Jalankan dari akar proyek. Gunakan perintah pertama hanya jika lingkungan belum dibuat.

```powershell
py -3.12 -m venv "$HOME\rsbp-env"
$py = "$HOME\rsbp-env\Scripts\python.exe"
& $py -m pip install -r requirements-streamlit.txt
& $py -m streamlit run ui/app.py
```

**Linux atau macOS**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-streamlit.txt
python -m streamlit run ui/app.py
```

### Membaca hasil

1. **Pilih proyek.** Data lokal sudah tersedia melalui Snapshot JSON. Contoh perpustakaan memakai enam karyawan dan batas empat anggota. Setiap keahlian memiliki contoh pekerjaan dan profil karyawan yang sesuai.
2. **Bandingkan tim.** Dari 56 kombinasi, 38 memenuhi kebutuhan awal. Dimas–Eka merupakan satu dari tiga pasangan terkecil yang setara. Dimas–Eka–Farhan memberi cadangan untuk ketiga keahlian.
3. **Uji ketidakhadiran.** Pilih susunan awal, anggota yang absen, lalu pengganti jika dibutuhkan. Tabel memperlihatkan nama untuk tiap keahlian. Buka rincian untuk meninjau alternatif, graf, dan jejak penilaian. Hasil simulasi dapat diunduh dalam format JSON.

[Pilihan proyek](docs/bukti/proyek.png) · [Perbandingan](docs/bukti/pilihan.png) · [Eka absen](docs/bukti/absen.png) · [Farhan menggantikan](docs/bukti/pulih.png) · [Farhan sejak awal](docs/bukti/evaluasi.png)

Pilihan 15 karyawan memperluas pencarian menjadi 1.940 kombinasi. Nanda memenuhi tiga kebutuhan sendirian selama hadir. Jika seorang diri dan absen, cakupannya nol. Sebanyak 19 tim tiga orang mempertahankan semua keahlian saat satu anggota absen. Lihat [metode dan hasil](docs/EVALUASI.md).

### Data dan verifikasi lanjutan

- **Tidak tersedia sejak awal** mengeluarkan karyawan dari pencarian serta daftar pengganti. **Siapa yang absen?** menguji anggota yang semula ada di dalam tim.
- Perubahan penilaian dan kebutuhan pilihan dari katalog 1.158 keahlian ESCO berlaku pada sesi simulasi. Unduhan JSON tidak menyertakan kata sandi. Koneksi Neo4j pada aplikasi hanya membaca data.
- Untuk pengujian lengkap, pasang `python -m pip install -r requirements.txt` dengan Python dari lingkungan proyek. Di PowerShell gunakan `& $py -m pip install -r requirements.txt` dan `& $py -m pytest -q`. Untuk kode di bawah ini, `python` merujuk pada interpreter di lingkungan tersebut.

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
├── ui/                                                 # Aplikasi Streamlit (kebutuhan, perbandingan, simulasi dan bukti)
├── scripts/                                            # Skrip evaluasi, benchmark, ekspor snapshot, dan validasi ontologi
├── docs/                                               # Hasil evaluasi, benchmark, log Neo4j/HermiT/pytest, dan tangkapan layar bukti
└── tests/                                              # 84 pengujian otomatis (30 kasus acuan, integrasi, jaringan, state hygiene)
```

---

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
- [84 tes otomatis](docs/pytest.txt) memeriksa model, integrasi, simulasi, jaringan, contoh acuan dan antarmuka. Pemeriksaan langsung [Neo4j](docs/neo4j.txt) dan [HermiT](docs/hermit.txt) dilakukan terpisah.
