# Pembagian Tugas (Jobdesc) Final Project RSBP

**Judul Proyek:** Sistem Pendukung Pembentukan Tim Proyek dan Analisis Ketahanan Kompetensi Berbasis Knowledge Graph ESCO Menggunakan Neo4j  
**Kelompok:** Kelompok I  
**Dosen Pengajar:** Adhatus Solichah Ahmadiyah, Ir., S.Kom., M.Sc.  
**Anggota Kelompok:**
1. **Achmad Hasan Al Fikri** - `5025231052`
2. **Aji Zaenul Musthofa** - `5025241065`
3. **Arya Rangga Putra Pratama** - `5025241072`
4. **Hajendra Herlambang** - `5025241101`

---

## Ringkasan Tools yang Digunakan

| Kategori | Tools / Teknologi | Keterangan |
| :--- | :--- | :--- |
| **Sumber Data** | ESCO v1.2.1 English CSV (`ESCO dataset - v1.2.1 - classification - en - csv/`) | 19 berkas CSV mentah; cakupan ICT ISCO 25 & 35 (97 pekerjaan, 1.158 kompetensi langsung, 167 induk tambahan, 5.959 relasi) |
| **Pemodelan Ontologi** | **Protégé 5.6.9** (OWL 2, Turtle, Reasoner HermiT, SWRL), `owlready2`, `rdflib` | 18 kelas, reifikasi `Availability`/`TeamScenario`/`SupportCheck`/`Support`, 4 aturan SWRL (R1-R4), validasi konsistensi & konflik |
| **Knowledge Graph** | **Neo4j Community 5.26** (Neo4j Browser, Cypher, `RSBP_ALL_IN_ONE.cypher`) | 1.879 simpul, 10.769 relasi, 1 constraint unik, 3 indeks, 8 kueri berparameter, 9 cek integritas |
| **Backend & Pengujian** | **Python 3.12** (`neo4j`, `pandas`, `networkx`, `pytest`) | Audit data, enumerasi 1.940 kombinasi, simulasi absensi & pengganti, evaluasi subgraf, 30 kasus acuan, benchmark, 84 tes otomatis |
| **Prototipe Antarmuka** | **Streamlit** (`streamlit`, `graphviz`, `pyvis`) | Aplikasi web tiga langkah (pilih proyek, bandingkan tim, uji absensi dan pengganti) dengan mode Snapshot JSON dan Neo4j live |
| **Kolaborasi & Dokumentasi** | **Git / GitHub**, **Markdown**, **Pengolah Dokumen & Slide Presentasi** | Version control, laporan akhir akademik, dan materi demonstrasi |

---

## Tabel Pembagian Tugas (Jobdesc) per Step RSBP

| Step RSBP | Nama dan NRP Mahasiswa beserta Deskripsi yang Dilakukan |
| :--- | :--- |
| **Step 1: Akuisisi & Audit Data** | **Arya Rangga Putra Pratama (5025241072):** Melakukan audit dan pembersihan 19 berkas CSV ESCO v1.2.1 (`src/data_audit.py`), penyaringan 97 pekerjaan ICT (ISCO 25 dan 35) serta 1.158 kompetensi langsung (`data/clean/*`), pencatatan 25 duplikat (`duplicates.csv`), penyusunan kamus data (`data_dictionary.md`), verifikasi URI kebutuhan proyek dan alasan penetapan (`reasons.csv`), serta ekspor `data/snapshot.json` dan checksum `docs/audit.json` menggunakan Python dan CSV ESCO. |
| **Step 1: Akuisisi & Audit Data** | **Aji Zaenul Musthofa (5025241065):** Menginisialisasi dan menata struktur repositori GitHub proyek, memisahkan dan mengekspor seluruh dataset sintetis terstruktur (`data/synthetic/`: 8 berkas CSV untuk 15 kandidat A sampai O, 75 penilaian, 3 proyek, 8 tim, 16 skenario, 240 ketersediaan, serta `synthetic_manifest.json` dengan checksum SHA-256), serta memastikan pemisahan semantik antara fakta ESCO dan data sintetis menggunakan Python dan Git. |
| **Step 2: Pemodelan Ontologi** | **Arya Rangga Putra Pratama (5025241072):** Merancang dan membangun ontologi OWL 2 (`ontology/rsbp_team_resilience.owl` dan `.ttl` melalui `ontology/build_ontology.py`) yang memuat 18 kelas, reifikasi `Availability`, `TeamScenario`, `SupportCheck`, dan `Support`, 4 aturan SWRL (R1-R4), serta menjalankan validasi konsistensi reasoner HermiT dan dua uji injeksi konflik pada Protégé 5.6.9 (`docs/hermit.txt`, `docs/bukti/protege.png`, `ontology/VALIDASI.md`). |
| **Step 2: Pemodelan Ontologi** | **Aji Zaenul Musthofa (5025241065):** Menyusun spesifikasi *Object Properties*, *Domain/Range*, kardinalitas, batas semantik *open-world* untuk status `unknown`, serta dokumentasi pemetaan formal OWL 2 ke Property Graph Neo4j (`ontology/owl_neo4j_mapping.md`). |
| **Step 3: Representasi Knowledge Graph** | **Aji Zaenul Musthofa (5025241065):** Menyusun, memelihara, dan memverifikasi skrip utama `RSBP_ALL_IN_ONE.cypher` (1.879 simpul, 10.769 relasi, 1 constraint unik, dan 3 indeks) beserta parser lokal *quote-aware* dan verifikasi 9 pemeriksaan integritas Blok 64 (`src/network_eval.py`) untuk Neo4j Community 5.26. |
| **Step 3: Representasi Knowledge Graph** | **Arya Rangga Putra Pratama (5025241072):** Mengembangkan 8 berkas kueri Cypher berparameter (`neo4j/queries/*.cypher`), modul loader impor penuh dan impor CSV (`src/neo4j_loader.py`, `src/neo4j_client.py`), protokol isolasi skenario (*state hygiene*), serta menguji eksekusi langsung pada dua basis data kosong Neo4j 5.26 (`docs/neo4j.txt`, `docs/neo4j-csv.txt`, `docs/neo4j-verify.txt`, `docs/bukti/neo4j.png`). |
| **Step 3: Representasi Knowledge Graph** | **Hajendra Herlambang (5025241101):** Membantu sebagian kecil pekerjaan pada tahap Neo4j berupa pengecekan ringan tampilan graf dan uji coba eksekusi beberapa kueri contoh di Neo4j Browser. |
| **Step 4: Inferensi & Pencarian Kombinasi** | **Aji Zaenul Musthofa (5025241065):** Menyusun kontrak struktur data bersama (`src/schemas.py`) dan mengimplementasikan modul simulasi ketidakhadiran anggota, aturan 5 status Tabel 3, perhitungan `W(p, T)`, serta pencarian kandidat pengganti penuh, parsial, dan tidak ada (`src/simulation.py`) dengan Python. |
| **Step 4: Inferensi & Pencarian Kombinasi** | **Arya Rangga Putra Pratama (5025241072):** Mengimplementasikan mesin enumerasi eksak 1.940 kombinasi, peringkat berdasarkan jumlah anggota minimum dan cadangan keahlian, antarmuka CLI (`rsbp_team/*`), evaluasi aturan dukungan (`src/rules.py`, `src/optimizer.py`), validasi masukan skenario, serta generator penjelasan berbasis bukti (`src/explainer.py`, `src/scenario.py`) dengan Python. |
| **Step 5: Prototipe Antarmuka (Streamlit)** | **Aji Zaenul Musthofa (5025241065):** Membangun halaman Streamlit simulasi ketidakhadiran, rekomendasi kandidat pengganti, tabel kehilangan tiap anggota, dan visualisasi subgraf Graphviz/PyVis (`ui/page_simulation.py`) yang mendukung mode offline dan Neo4j live. |
| **Step 5: Prototipe Antarmuka (Streamlit)** | **Arya Rangga Putra Pratama (5025241072):** Mengintegrasikan aplikasi utama (`app.py`, `ui/app.py`), halaman input proyek dan ekspor skenario (`ui/page_input.py`), halaman rekomendasi tim (`ui/page_recommend.py`), halaman evaluasi dan graf (`ui/page_explain.py`), penyempurnaan integrasi `ui/page_simulation.py`, serta pengambilan tangkapan layar bukti antarmuka (`docs/bukti/pilihan.png`, `evaluasi.png`, `absen.png`). |
| **Step 6: Evaluasi & Pengujian** | **Arya Rangga Putra Pratama (5025241072):** Menyusun 30 kasus acuan (`tests/golden.csv`, 90 keputusan), menjalankan evaluasi Precision/Recall 100% (`docs/metrics.json`, `docs/predictions.csv`), pengukuran benchmark performa 30 pengulangan (`scripts/benchmark.py`, `docs/benchmark.md`), ringkasan evaluasi (`docs/EVALUASI.md`), serta pengujian otomatis lintas jalur (`test_reference_cases.py`, `test_integration.py`, `test_independent_and_hygiene.py`). |
| **Step 6: Evaluasi & Pengujian** | **Aji Zaenul Musthofa (5025241065):** Mengimplementasikan evaluasi struktur jaringan pada subgraf tim aktif (`src/network_eval.py`: derajat penyedia lokal, komponen terhubung, dan relevansi keputusan 8 tim) beserta 10 pengujian otomatis (`tests/test_network_eval.py`), verifikasi silang perhitungan Tabel 2, serta peninjauan dan penggabungan integrasi PR #1 dan PR #2 hingga seluruh 72 tes `pytest` lulus pada branch `main`. |
| **Step 6: Evaluasi & Pengujian** | **Achmad Hasan Al Fikri (5025231052):** Membantu sebagian kecil pengujian (*testing*) ringan pada beberapa skenario contoh untuk pengecekan keluaran sistem. |
| **Step 7: Pertemuan Terakhir - Demo & Pengumpulan Laporan** | **Aji Zaenul Musthofa (5025241065):** Mengoordinasikan dan menyusun Laporan Akhir lengkap (struktur akademik, penyajian metode, hasil Neo4j, simulasi ketidakhadiran, evaluasi jaringan, dan penyatuan seluruh bukti), memfinalisasi dokumentasi serta kebersihan repositori GitHub `main` (`README.md`, `JOBDESC.md`), menyiapkan alur demonstrasi, dan membawakan demo Knowledge Graph Neo4j serta simulasi ketidakhadiran. |
| **Step 7: Pertemuan Terakhir - Demo & Pengumpulan Laporan** | **Arya Rangga Putra Pratama (5025241072):** Menyediakan seluruh artefak bukti pengujian (ontologi Protégé/HermiT, log Neo4j, 30 kasus acuan, benchmark, dan tangkapan layar), meninjau dan menyempurnakan konsistensi teknis Laporan Akhir beserta materi demonstrasi, serta membawakan demo ontologi Protégé, mesin pencarian kombinasi, dan hasil evaluasi. |
| **Step 7: Pertemuan Terakhir - Demo & Pengumpulan Laporan** | **Hajendra Herlambang (5025241101):** Membantu sebagian kecil pekerjaan pada tahap penyusunan dan perapian penulisan Laporan Akhir. |
| **Step 7: Pertemuan Terakhir - Demo & Pengumpulan Laporan** | **Achmad Hasan Al Fikri (5025231052):** Membantu finalisasi materi presentasi (PPT) untuk sesi demonstrasi pada pertemuan terakhir. |
