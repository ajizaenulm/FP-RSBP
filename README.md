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

## Struktur Repositori

```text
FP-RSBP/
├── ESCO dataset - v1.2.1 - classification - en - csv/  # 19 file CSV mentah ESCO v1.2.1 (jangan ubah)
├── Proposal_FP_RSBP_Pembentukan_Tim_Template_Baru.pdf  # Proposal resmi kelompok
├── RSBP_ALL_IN_ONE.cypher                              # Skrip impor Neo4j 5.26 (1.879 node, 10.769 relasi)
├── JOBDESC.md                                          # Pembagian tugas 2 kolom per Step RSBP & panduan paralel
├── .env.example                                        # Template konfigurasi Neo4j lokal
├── requirements.txt                                    # Dependensi Python & Streamlit
├── data/                                               # Output CSV bersih (clean/) & skenario sintetis (synthetic/)
├── ontology/                                           # File ontologi Protégé (.owl) — edit estafet!
├── neo4j/queries/                                      # Kumpulan query Cypher berparameter & visualisasi
├── src/                                                # Modul Python (schemas.py = kontrak bersama)
├── ui/                                                 # Prototipe antarmuka Streamlit (streamlit run ui/app.py)
└── tests/                                              # Pengujian otomatis (30 kasus acuan, performa, jaringan, hygiene)
```

---

## Panduan Cepat Mulai Kerja untuk Setiap Anggota

### 1. Clone Repositori & Buat Branch Masing-Masing dari `main`
```bash
git clone https://github.com/ajizaenulm/FP-RSBP.git
cd FP-RSBP
git checkout -b dev/<nama>
```
*(Ganti `<nama>` dengan `achmad`, `aji`, `arya`, atau `hajendra` — atau boleh juga per fitur/step, mis. `feat/<nama>-<step>`.)*

### 2. Setup Environment Python
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Setup Neo4j Community 5.26 Lokal
1. Salin `.env.example` menjadi `.env`, lalu isi `NEO4J_PASSWORD` sesuai Neo4j lokal kamu (**jangan pernah commit `.env`**).
2. Import basis data awal menggunakan `RSBP_ALL_IN_ONE.cypher` (lewat Neo4j Browser multi-statement editor atau `cypher-shell`):
   ```bash
   cypher-shell -a bolt://localhost:7687 -u neo4j -d neo4j -f RSBP_ALL_IN_ONE.cypher
   ```
3. Pastikan total node = **1.879** dan relasi = **10.769**, serta semua cek integritas (Blok 64) menghasilkan `violations = 0`.

### 4. Aturan Kerja Harian (Anti-Konflik)
1. **Jangan push langsung ke `main`.** Buat branch sendiri dari `main` (`git checkout -b dev/<nama>` atau `git checkout -b feat/<nama>-<step>`), lalu kerjakan tugasmu di sana.
2. **Patuhi kontrak data bersama** di `src/schemas.py` agar modul Python (Step 4) dan halaman Streamlit (Step 5) bisa dikerjakan paralel.
3. **Sebelum mulai kerja tiap sesi**, tarik pembaruan terbaru dari `main`:
   ```bash
   git checkout dev/<nama>
   git pull origin main
   ```
4. **Setelah selesai 1 fitur/step**, commit & push branch kamu ke GitHub, lalu buka **Pull Request ke `main`** untuk review singkat 1 teman:
   ```bash
   git add .
   git commit -m "step4: implementasi <ringkasan fitur>"
   git push -u origin dev/<nama>
   ```
5. **Khusus file `.owl` di `ontology/`**: kerjakan estafet sesuai urutan di [ontology/README.md](./ontology/README.md) agar tidak terjadi konflik XML.
