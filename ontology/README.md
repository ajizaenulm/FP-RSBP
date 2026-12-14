# Folder Ontologi (Protégé / OWL 2)

> **Aturan Anti-Konflik Git untuk File `.owl`:**
> File `.owl` berformat XML/RDF sehingga rawan konflik jika diedit bersamaan di dua branch berbeda. Kerjakan secara **estafet cepat**: tarik versi terbaru dari `main` → edit di branch masing-masing → Pull Request & merge ke `main` → kabari di grup untuk anggota berikutnya.

### Urutan Estafet di Folder Ini
1. **`dev/achmad` (Achmad Hasan Al Fikri — 5025231052):** Buat kerangka kelas (*Class Hierarchy*), *Disjoint Classes*, dan *Data Properties* → merge ke `main`.
2. **`dev/aji` (Aji Zaenul Musthofa — 5025241065):** Tambahkan *Object Properties*, *Domain/Range*, *Cardinality*, dan tabel pemetaan OWL ↔ Neo4j → merge ke `main`.
3. **`dev/arya` (Arya Rangga Putra Pratama — 5025241072):** Masukkan *Individuals* contoh Tabel 2 Proposal, jalankan Reasoner (HermiT/Pellet), simpan bukti konsistensi → merge ke `main`.
4. **`dev/hajendra` (Hajendra Herlambang — 5025241101):** Tambahkan aturan positif SWRL (Drools/Pellet) untuk predikat `Dukungan` (objek + relasi biner) dan dokumentasi batas OWL vs Cypher/Python → merge ke `main`.

## Versi terintegrasi

Buka [rsbp_team_resilience.owl](rsbp_team_resilience.owl) dengan Protégé. Lihat [cara menguji HermiT dan pemetaan properti yang diimplementasikan](VALIDASI.md). Bentuk Turtle berada di folder yang sama. Jalankan generator ketika data keputusan berubah dan periksa kedua format bersamaan.

[Dokumen pemetaan awal](owl_neo4j_mapping.md) tetap tersedia sebagai rancangan. Kelas AvailabilityRecord pada rancangan direalisasikan sebagai Availability dengan availabilityOf, inScenario dan isAvailable. Objek SupportCheck berhubungan dengan TeamScenario. Hanya pemeriksaan yang memenuhi R3 menjadi Support. R4 mengikat hasil akhir pada pasangan tim dan skenario. Kemampuan lama tidak ikut aktif dalam skenario absen. Graf menyimpan seluruh konsep TIK, sedangkan individu OWL berfokus pada lima kompetensi dalam skenario pengujian.
