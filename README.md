# FP-RSBP — Sistem Pendukung Pembentukan Tim Proyek & Analisis Ketahanan Kompetensi

Final Project Mata Kuliah **Rekayasa Sistem Berbasis Pengetahuan (RSBP)**  
Departemen Teknik Informatika, FTEIC — Institut Teknologi Sepuluh Nopember (2026)  
**Dosen Pengajar:** Adhatus Solichah Ahmadiyah, Ir., S.Kom., M.Sc.

## Anggota Kelompok & Branch Git

| Nama Mahasiswa | NRP | Saran Nama Branch | Fokus File Utama |
| :--- | :--- | :--- | :--- |
| **Achmad Hasan Al Fikri** | `5025231052` | `dev/achmad` | `src/data_audit.py`, `src/neo4j_loader.py`, `src/optimizer.py`, `ui/page_explain.py`, `tests/test_data_and_perf.py`, `data/clean/` |
| **Aji Zaenul Musthofa** | `5025241065` | `dev/aji` | `RSBP_ALL_IN_ONE.cypher`, `data/synthetic/`, `src/simulation.py`, `src/network_eval.py`, `ui/page_simulation.py`, `tests/test_network_eval.py` |
| **Arya Rangga Putra Pratama** | `5025241072` | `dev/arya` | `neo4j/queries/`, `src/neo4j_client.py`, `src/rules.py`, `ui/page_recommend.py`, `tests/test_golden_30_cases.py`, `ontology/` (instance & reasoner) |
| **Hajendra Herlambang** | `5025241101` | `dev/hajendra` | `src/explainer.py`, `ui/app.py`, `ui/page_input.py`, `tests/test_independent_and_hygiene.py`, `ontology/` (SWRL & batas semantik), `neo4j/queries/` (visualisasi) |

> **Daftar Tugas Lengkap (2 Kolom per Step RSBP):** lihat [JOBDESC.md](./JOBDESC.md).  
> **Dokumen Proposal Acuan:** [Proposal_FP_RSBP_Pembentukan_Tim_Template_Baru.pdf](./Proposal_FP_RSBP_Pembentukan_Tim_Template_Baru.pdf).  
> **Google Docs Laporan Akhir:** [Buka Google Docs Laporan](https://docs.google.com/document/d/1wE_g3EzKvtPBGrBh8-dInqQyTnuWd5GjbeTORVRckQI/edit) *(pastikan menulis Laporan Akhir di tab khusus topik Pembentukan Tim & Ketahanan Kompetensi)*.

---

## Menjalankan aplikasi lengkap

Gunakan Python 3.12. Jalankan perintah berikut dari folder yang berisi README ini. Contoh memakai PowerShell Windows dan tidak membutuhkan aktivasi lingkungan.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run ui/app.py
```

Di Linux atau macOS gunakan `python3.12 -m venv .venv` lalu `source .venv/bin/activate`. Di Windows gunakan `.\.venv\Scripts\Activate.ps1` jika ingin mengaktifkan lingkungan. Setelah aktif, perintah di bawah bisa dijalankan dengan `python`. Alternatifnya, gunakan jalur Python dalam .venv seperti di atas. Jalankan `python -m pip install -r requirements.txt` untuk memasang dependensi.

### Demo tanpa server

1. Jalankan `python -m streamlit run ui/app.py` lalu buka alamat lokal yang muncul. `app.py` di akar repo juga dapat dipakai. Mode **Snapshot JSON** sudah berisi seluruh fakta untuk demo.
2. Pilih **Prototipe aplikasi data**, batas empat, dan **A–F sesuai Tabel 2**. Mode ringkas menampilkan D dan E. Mode tahan gangguan menampilkan D, E dan F. Kembalikan ke **Semua kandidat** untuk membandingkan 1.940 kombinasi.
3. Pada **Evaluasi dan graf**, buka jejak bukti. Masuk ke **Simulasi absensi** untuk menguji E absen dari D dan E. Python kehilangan penyedia dan cakupan turun ke 2/3. Ulangi dengan D, E dan F untuk memperoleh 3/3.
4. Coba A dan D dengan D absen. B memulihkan SQL saja. L atau N memulihkan SQL dan pengujian. Jika L dan N tidak tersedia sejak awal, tidak ada solusi penuh dengan satu pengganti.
5. Pilih kompetensi sendiri dari ESCO, catat alasannya dan sesuaikan penilaian sintetis. Panel **Catatan dan ekspor skenario** menyimpan salinan JSON untuk laporan. Antarmuka tidak menulis perubahan ke Neo4j.

### Neo4j, ontologi dan pengujian

Salin `.env.example` ke `.env` untuk konfigurasi Neo4j lokal. Gunakan Neo4j Community 5.26 dan basis data kosong khusus proyek untuk impor pertama. Jangan commit berkas .env. Pilih **satu** jalur impor.

- `python -m src.neo4j_loader --import-empty` menjalankan skrip Cypher lengkap.
- `python -m src.neo4j_loader --import-csv` membaca CSV bersih dan sintetis serta metadata, hubungan induk dan cakupan kandidat dari skrip Cypher. Pemeriksaan kesesuaian dilakukan sebelum impor.
- `python -m src.neo4j_loader` memeriksa basis data yang sudah diimpor tanpa menulis ulang isinya. Pilih sumber Neo4j pada sidebar untuk memasukkan konfigurasi akses dan mencoba data langsung.

Gunakan `python scripts/validate_ontology.py` dengan Java 21 di PATH untuk memeriksa OWL, Turtle, HermiT dan aturan SWRL. Baca [cara membuka ontologi](ontology/VALIDASI.md) serta [parameter Cypher](neo4j/queries/README.md).

```bash
python -m pytest -q
python -m scripts.evaluate_project
python scripts/benchmark.py --repeat 30 --out docs/benchmark.md
python -m rsbp_team search --project project:demo --mode resilient
```

Perintah regenerasi berikut diperlukan bila sumber berubah. Lakukan dalam urutan ini. Periksa perubahan data dan jalankan ulang seluruh pengujian setelahnya.

```bash
python scripts/export_snapshot.py RSBP_ALL_IN_ONE.cypher data/snapshot.json
python -m src.data_audit "ESCO dataset - v1.2.1 - classification - en - csv"
python ontology/build_ontology.py
python scripts/validate_ontology.py
```

### Bukti dan pembagian modul

[Hasil evaluasi](docs/EVALUASI.md) · [Tangkapan layar](docs/bukti) · [Kamus dan asal data](data/clean/data_dictionary.md) · [Pengujian](tests/README.md)

Modul `rsbp_team/` memuat inti pencarian, perhitungan dan CLI. Modul `src/` menyediakan fungsi untuk kontrak bersama di schemas.py, validasi data, koneksi dan simulasi Aji. Antarmuka mengirim satu snapshot yang sama ke semua tab. Tes membandingkan hasil perhitungan kedua jalur.


## Kolaborasi

### Aturan Kerja Harian (Anti-Konflik)
1. **Jangan push langsung ke `main`.** Buat branch sendiri dari `main` (`git checkout -b dev/<nama>` atau `git checkout -b feat/<nama>-<step>`), lalu kerjakan tugasmu di sana.
2. **Patuhi kontrak data bersama** di `src/schemas.py` agar modul Python (Step 4) dan halaman Streamlit (Step 5) bisa dikerjakan paralel.
3. **Sebelum mulai kerja tiap sesi**, tarik pembaruan terbaru dari `main`:
   ```bash
   git checkout dev/<nama>
   git pull origin main
   ```
4. **Setelah selesai 1 fitur/step**, commit & push branch kamu ke GitHub, lalu buka **Pull Request ke `main`** untuk review singkat 1 teman:
   ```bash
   git add -p
   git commit -m "step4: implementasi <ringkasan fitur>"
   git push -u origin dev/<nama>
   ```
5. **Khusus file `.owl` di `ontology/`**: kerjakan estafet sesuai urutan di [ontology/README.md](./ontology/README.md) agar tidak terjadi konflik XML.
