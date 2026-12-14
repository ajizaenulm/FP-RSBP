# Folder Query Cypher & Visualisasi Neo4j

Seluruh kueri pada folder ini bersifat hanya-baca (*read-only*) terhadap basis data Neo4j Community 5.26 yang dimuat dari `../RSBP_ALL_IN_ONE.cypher` (1.879 simpul, 10.769 relasi).

## Menjalankan Kueri pada Neo4j Browser

Setel parameter berikut satu per satu, kemudian salin isi berkas Cypher yang diperlukan ke editor Neo4j Browser:

```cypher
:param projectId => 'project:demo'
:param teamId => 'team:compact'
:param scenarioId => 'scenario:baseline'
:param keyword => 'Python'
:param absentCode => 'E'
:param uri => 'http://data.europa.eu/esco/skill/ccd0a1d9-afda-43d9-b901-96344886e14d'
```

| Berkas | Parameter | Isi |
| :--- | :--- | :--- |
| `katalog.cypher` | `keyword` | Katalog TIK langsung berdasarkan label |
| `kebutuhan.cypher` | `projectId` | URI kebutuhan wajib dan sumber keputusan |
| `dukungan.cypher` | `teamId`, `scenarioId` | Nilai H, U, penyedia tunggal, dan daftar kandidat |
| `absensi.cypher` | `teamId`, `scenarioId`, `absentCode` | Kebutuhan yang kehilangan dukungan |
| `alternatif.cypher` | `teamId`, `scenarioId`, `absentCode` | Pengganti penuh atau parsial di luar tim |
| `hierarki.cypher` | `uri` | Induk langsung pada hubungan `BROADER` |
| `visualisasi_demo.cypher` | `teamId`, `scenarioId` | Subgraf kebutuhan, penilaian, dan penyedia aktif |
| `integrity_checks.cypher` | tanpa parameter | Sembilan pemeriksaan integritas (harus 0 pelanggaran) |

Untuk menguji isolasi skenario (*state hygiene*), jalankan `dukungan.cypher` pada `scenario:baseline`, ubah `scenarioId` menjadi `scenario:absent_E`, lalu kembalikan ke `scenario:baseline`: cakupan tim D dan E harus berubah dari 3/3 ke 2/3 lalu kembali ke 3/3.
