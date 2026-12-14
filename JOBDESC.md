# Pembagian Tugas (Jobdesc) Final Project RSBP

**Judul Proyek:** Sistem Pendukung Pembentukan Tim Proyek dan Analisis Ketahanan Kompetensi Berbasis Knowledge Graph ESCO Menggunakan Neo4j  
**Kelompok:** Kelompok I  
**Dosen Pengajar:** Adhatus Solichah Ahmadiyah, Ir., S.Kom., M.Sc.  
**Anggota Kelompok:**
1. **Achmad Hasan Al Fikri** — `5025231052`
2. **Aji Zaenul Musthofa** — `5025241065`
3. **Arya Rangga Putra Pratama** — `5025241072`
4. **Hajendra Herlambang** — `5025241101`

---

## Ringkasan Tools yang Digunakan

| Kategori | Tools / Teknologi | Keterangan |
| :--- | :--- | :--- |
| **Sumber Data** | ESCO v1.2.1 English CSV (`ESCO dataset - v1.2.1 - classification - en - csv/`) | 19 berkas CSV mentah; cakupan ICT ISCO 25 & 35 (97 pekerjaan, 1.158 kompetensi langsung, 167 induk tambahan, 5.959 relasi) |
| **Pemodelan Ontologi** | **Protégé 5.6.9** (OWL 2, Turtle, Reasoner HermiT, SWRL), `owlready2`, `rdflib` | 18 kelas, reifikasi `Availability`/`TeamScenario`/`SupportCheck`/`Support`, 4 aturan SWRL (R1–R4), validasi konsistensi & konflik |
| **Knowledge Graph** | **Neo4j Community 5.26** (Neo4j Browser, Cypher, `RSBP_ALL_IN_ONE.cypher`) | 1.879 simpul, 10.769 relasi, 1 constraint unik, 3 indeks, 8 kueri berparameter, 9 cek integritas |
| **Backend & Pengujian** | **Python 3.12** (`neo4j`, `pandas`, `networkx`, `pytest`) | Audit data, enumerasi 1.940 kombinasi, simulasi absensi & pengganti, evaluasi subgraf, 30 kasus acuan, benchmark, 72 tes otomatis |
| **Prototipe Antarmuka** | **Streamlit** (`streamlit`, `graphviz`, `pyvis`) | Aplikasi web 3 tab (Rekomendasi, Evaluasi & Graf, Simulasi Absensi) dengan mode Snapshot JSON dan Neo4j live |
| **Kolaborasi & Dokumentasi** | **Git / GitHub**, **Markdown**, **Pengolah Dokumen & Slide Presentasi** | Version control, laporan akhir akademik, dan materi demonstrasi |

---

## Tabel Pembagian Tugas (Jobdesc) per Step RSBP

| Step RSBP | Nama dan NRP Mahasiswa beserta Deskripsi yang Dilakukan |
| :--- | :--- |
| **Step 1: Akuisisi & Audit Data** | **Arya Rangga Putra Pratama (5025241072):** Melakukan audit dan pembersihan 19 berkas CSV ESCO v1.2.1 (`src/data_audit.py`), penyaringan 97 pekerjaan ICT (ISCO 25 dan 35) serta 1.158 kompetensi langsung (`data/clean/*`), pencatatan 25 duplikat (`duplicates.csv`), verifikasi URI kebutuhan proyek dan alasan penetapan (`reasons.csv`), serta ekspor `data/snapshot.json` dan checksum `docs/audit.json` menggunakan Python dan CSV ESCO. |
| **Step 1: Akuisisi & Audit Data** | **Aji Zaenul Musthofa (5025241065):** Menyiapkan inisialisasi repositori, memisahkan dan mengekspor seluruh dataset sintetis terstruktur (`data/synthetic/`: 8 berkas CSV untuk 15 kandidat A–O, 75 penilaian, 3 proyek, 8 tim, 16 skenario, 240 ketersediaan, serta `synthetic_manifest.json` dengan SHA-256) menggunakan Python dan Git. |
| **Step 1: Akuisisi & Audit Data** | **Hajendra Herlambang (5025241101):** Meninjau kesesuaian kamus data (`data/clean/data_dictionary.md`), jejak asal fakta (*provenance*), dan batasan semantik antara data ESCO dengan data sintetis terhadap rancangan proyek. |
| **Step 1: Akuisisi & Audit Data** | **Achmad Hasan Al Fikri (5025231052):** Berpartisipasi terbatas pada diskusi awal pemilihan topik dan peninjauan deskripsi ruang lingkup dataset pada tahap proposal. |
| **Step 2: Pemodelan Ontologi** | **Arya Rangga Putra Pratama (5025241072):** Merancang dan membangun ontologi OWL 2 (`ontology/rsbp_team_resilience.owl` dan `.ttl` melalui `build_ontology.py`) berisi 18 kelas, reifikasi `Availability`/`TeamScenario`/`SupportCheck`/`Support`, 4 aturan SWRL (R1–R4), serta menjalankan validasi konsistensi HermiT dan dua uji injeksi konflik pada Protégé 5.6.9 (`docs/hermit.txt`, `docs/bukti/protege.png`, `ontology/VALIDASI.md`). |
| **Step 2: Pemodelan Ontologi** | **Aji Zaenul Musthofa (5025241065):** Menyusun spesifikasi *Object Properties*, *Domain/Range*, kardinalitas, dan dokumentasi pemetaan formal OWL 2 ke Property Graph Neo4j (`ontology/owl_neo4j_mapping.md`). |
| **Step 2: Pemodelan Ontologi** | **Hajendra Herlambang (5025241101):** Meninjau konsistensi batas semantik *open-world* OWL untuk penilaian `unknown` dan pemisahan peran reasoning HermiT terhadap perhitungan Python/Cypher. |
| **Step 3: Representasi Knowledge Graph** | **Aji Zaenul Musthofa (5025241065):** Menyusun, memelihara, dan memverifikasi skrip utama `RSBP_ALL_IN_ONE.cypher` (1.879 simpul, 10.769 relasi, constraint dan indeks) beserta parser lokal *quote-aware* dan verifikasi 9 pemeriksaan integritas Blok 64 (`src/network_eval.py`) untuk Neo4j Community 5.26. |
| **Step 3: Representasi Knowledge Graph** | **Arya Rangga Putra Pratama (5025241072):** Mengembangkan 8 berkas kueri Cypher berparameter (`neo4j/queries/*.cypher`), modul loader impor penuh dan impor CSV (`src/neo4j_loader.py`, `src/neo4j_client.py`), serta menguji eksekusi langsung pada dua basis data kosong Neo4j 5.26 (`docs/neo4j.txt`, `docs/neo4j-csv.txt`, `docs/neo4j-verify.txt`, `docs/bukti/neo4j.png`). |
| **Step 3: Representasi Knowledge Graph** | **Hajendra Herlambang (5025241101):** Meninjau protokol isolasi skenario (*state hygiene*) agar pembacaan kueri tidak meninggalkan residu fakta antar-skenario. |
| **Step 4: Inferensi & Pencarian Kombinasi** | **Aji Zaenul Musthofa (5025241065):** Menyusun kontrak struktur data bersama (`src/schemas.py`) dan mengimplementasikan modul simulasi ketidakhadiran anggota, aturan 5 status Tabel 3, perhitungan `W(p, T)`, serta pencarian kandidat pengganti penuh/parsial/tidak ada (`src/simulation.py`) dengan Python. |
| **Step 4: Inferensi & Pencarian Kombinasi** | **Arya Rangga Putra Pratama (5025241072):** Mengimplementasikan mesin enumerasi eksak 1.940 kombinasi, peringkat terbuka Tim Ringkas vs Tim Tahan Gangguan, CLI (`rsbp_team/*`), evaluasi aturan dukungan (`src/rules.py`, `src/optimizer.py`), serta generator penjelasan (`src/explainer.py`, `src/scenario.py`) dengan Python. |
| **Step 4: Inferensi & Pencarian Kombinasi** | **Hajendra Herlambang (5025241101):** Melakukan peninjauan silang format penjelasan berbasis bukti dan validasi masukan skenario (penolakan kebutuhan kosong, kandidat tidak dikenal, dan batas anggota tidak valid). |
| **Step 5: Prototipe Antarmuka (Streamlit)** | **Aji Zaenul Musthofa (5025241065):** Membangun halaman Streamlit simulasi ketidakhadiran, rekomendasi pengganti, tabel kehilangan tiap anggota, dan visualisasi subgraf Graphviz/PyVis (`ui/page_simulation.py`) yang mendukung mode offline dan Neo4j live. |
| **Step 5: Prototipe Antarmuka (Streamlit)** | **Arya Rangga Putra Pratama (5025241072):** Mengintegrasikan aplikasi utama (`app.py`, `ui/app.py`), halaman input proyek dan ekspor skenario (`ui/page_input.py`), halaman rekomendasi tim (`ui/page_recommend.py`), halaman evaluasi dan graf (`ui/page_explain.py`), penyempurnaan integrasi `ui/page_simulation.py`, serta pengambilan tangkapan layar bukti (`docs/bukti/pilihan.png`, `evaluasi.png`, `absen.png`). |
| **Step 5: Prototipe Antarmuka (Streamlit)** | **Hajendra Herlambang (5025241101):** Melakukan uji pakai (*user acceptance check*) alur demonstrasi antarmuka Streamlit dari pemilihan kebutuhan ESCO hingga simulasi ketidakhadiran. |
| **Step 6: Evaluasi & Pengujian** | **Arya Rangga Putra Pratama (5025241072):** Menyusun 30 kasus acuan (`tests/golden.csv`, 90 keputusan), menjalankan evaluasi Precision/Recall (`docs/metrics.json`, `docs/predictions.csv`), pengukuran benchmark performa 30 pengulangan (`scripts/benchmark.py`, `docs/benchmark.md`), ringkasan evaluasi (`docs/EVALUASI.md`), serta pengujian otomatis (`test_reference_cases.py`, `test_integration.py`, `test_independent_and_hygiene.py`). |
| **Step 6: Evaluasi & Pengujian** | **Aji Zaenul Musthofa (5025241065):** Mengimplementasikan evaluasi struktur jaringan pada subgraf tim aktif (`src/network_eval.py`: derajat penyedia lokal, komponen terhubung, relevansi keputusan 8 tim) dan 10 pengujian otomatis (`tests/test_network_eval.py`), serta meninjau dan menggabungkan integrasi PR #1 dan PR #2 hingga seluruh 72 tes `pytest` lulus pada `main`. |
| **Step 6: Evaluasi & Pengujian** | **Hajendra Herlambang (5025241101):** Membantu verifikasi silang perhitungan manual kasus Tabel 2 dan pengecekan kelengkapan bukti evaluasi terhadap kriteria penerimaan proyek. |
| **Step 7: Pertemuan Terakhir — Demo & Pengumpulan Laporan** | **Aji Zaenul Musthofa (5025241065):** Menyusun dan memfinalisasi repositori GitHub `main`, mengoordinasikan penyusunan Laporan Akhir (bagian Knowledge Graph Neo4j, simulasi ketidakhadiran, evaluasi jaringan, dan integrasi bukti), serta membawakan demonstrasi Neo4j dan simulasi ketidakhadiran. |
| **Step 7: Pertemuan Terakhir — Demo & Pengumpulan Laporan** | **Arya Rangga Putra Pratama (5025241072):** Menyediakan seluruh artefak bukti pengujian (ontologi Protégé/HermiT, log Neo4j, 30 kasus acuan, benchmark, dan tangkapan layar), meninjau konsistensi teknis laporan, serta membawakan demonstrasi ontologi Protégé, pencarian kombinasi, dan hasil evaluasi. |
| **Step 7: Pertemuan Terakhir — Demo & Pengumpulan Laporan** | **Hajendra Herlambang (5025241101):** Menyusun materi presentasi demonstrasi, merapikan penyajian dan keterbacaan Laporan Akhir beserta lampiran, serta membawakan penjelasan berbasis bukti dan penutup. |
| **Step 7: Pertemuan Terakhir — Demo & Pengumpulan Laporan** | **Achmad Hasan Al Fikri (5025231052):** Membantu pembacaan akhir (*proofreading*) dokumen laporan menjelang pengumpulan dan menghadiri sesi demonstrasi akhir. |
