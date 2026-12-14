# Folder Query Cypher & Visualisasi Neo4j

- **`dev/aji`:** Pemeliharaan & verifikasi `../RSBP_ALL_IN_ONE.cypher` (1.879 node, 10.769 relasi).
- **`dev/achmad`:** Query cek integritas data pasca-impor (`integrity_checks.cypher`).
- **`dev/arya`:** Kumpulan query Cypher berparameter (`$projectId`, `$scenarioId`, `$teamId`, `$keyword`, `$absentCode`).
- **`dev/hajendra`:** Query visualisasi graf Neo4j Browser (`visualisasi_demo.cypher`) & protokol isolasi skenario (*state hygiene*).

## Menjalankan kueri pada Neo4j Browser

Setel parameter berikut satu per satu. Kemudian salin isi berkas Cypher yang diperlukan ke editor Neo4j Browser.

```
:param projectId => 'project:demo'
:param teamId => 'team:compact'
:param scenarioId => 'scenario:baseline'
:param keyword => 'Python'
:param absentCode => 'E'
:param uri => 'http://data.europa.eu/esco/skill/ccd0a1d9-afda-43d9-b901-96344886e14d'
```

| Berkas | Parameter | Isi |
|---|---|---|
| katalog.cypher | keyword | Katalog TIK langsung berdasarkan label |
| kebutuhan.cypher | projectId | URI kebutuhan dan sumber keputusan |
| dukungan.cypher | teamId, scenarioId | H, U, penyedia tunggal dan daftar kandidat |
| absensi.cypher | teamId, scenarioId, absentCode | Kebutuhan yang kehilangan dukungan |
| alternatif.cypher | teamId, scenarioId, absentCode | Pengganti penuh atau parsial di luar tim |
| hierarki.cypher | uri | Induk langsung pada hubungan BROADER |
| visualisasi_demo.cypher | teamId, scenarioId | Subgraf kebutuhan, penilaian dan penyedia aktif |
| integrity_checks.cypher | tanpa parameter | Sembilan pemeriksaan integritas |

Seluruh kueri di sini hanya membaca data. Untuk menguji isolasi, jalankan dukungan pada kondisi awal, ganti scenarioId menjadi scenario:absent_E, lalu kembalikan ke scenario:baseline. Cakupan tim D dan E harus berubah dari 3/3 ke 2/3 lalu kembali ke 3/3. Saat memakai absensi.cypher atau alternatif.cypher, pilih skenario dengan anggota yang diuji masih hadir di awal.
