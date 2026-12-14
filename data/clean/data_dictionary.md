# Kamus data dan asal fakta

Sumber referensi adalah [ESCO 1.2.1 bahasa Inggris](https://esco.ec.europa.eu/en/use-esco/download) dari Komisi Eropa, dengan ID graf `dataset:esco:1.2.1:en`. Arsip GitHub memuat 19 CSV mentah. Sidik SHA-256 tersedia di [audit](../../docs/audit.json). Identitas konsep ditentukan oleh URI. Label yang mirip tidak digabung.

| Berkas atau entitas | Kunci dan isi | Pemakaian |
|---|---|---|
| occupations.csv | conceptUri, preferredLabel, iscoGroup | 97 pekerjaan dengan awalan ISCO 25 atau 35 |
| skills.csv | conceptUri, preferredLabel, modifiedDate, skillType | 1.158 kompetensi langsung dan 167 induk |
| relations.csv | occupationUri, skillUri, relationType | 5.959 kebutuhan pekerjaan. Status essential atau optional berada pada hubungan ini |
| catalog.csv | uri, name, skill_type | Pilihan langsung di Streamlit. Lima jenis kosong tetap kosong |
| duplicates.csv | uri, previous, selected, oldDate, newDate, changed | 25 baris berlebih. Pilih tanggal revisi terbaru, lalu baris terakhir bila sama |
| candidates, assessments | candidate_id, competency_uri, status, evidence | Kandidat A–O dan 75 penilaian sintetis |
| projects, project_requirements, reasons | project_id, competency_uri | Kebutuhan wajib per proyek dan usulan alasan sintetis |
| teams, team_members | team_id, candidate_id | Delapan tim contoh. Keanggotaan tidak berubah saat seseorang absen |
| scenarios, availability | scenario_id, candidate_id, available | Satu kondisi awal dan 15 absensi tunggal. Tersedia 240 pasangan eksplisit |
| snapshot.json | ID proyek, kandidat, URI, skenario | Salinan keputusan lokal untuk antarmuka dan CLI |
| skenario.json | assessed_at, evidence, reason, unavailable | Ekspor lokal dari sidebar. Waktu penilaian lama tidak diketahui dan disimpan sebagai null |

CSV profil terletak di [data/synthetic](../synthetic). File reasons.csv berisi usulan alasan berdasarkan fungsi tiap proyek, terpisah dari ekspor otomatis Aji. Perubahan penilaian pengguna hanya berlaku di sesi Streamlit. Waktu pada data baru adalah waktu simulasi yang dipilih pengguna.

Status owned berarti dinilai menguasai, developing berarti masih perlu pengembangan, dan unknown berarti belum dinilai. Data yang hilang dihitung sebagai unknown. Hanya kandidat tersedia dengan status owned yang dihitung sebagai penyedia. Hierarki BROADER menyatakan klasifikasi. Keahlian kandidat harus didukung penilaian eksplisit. Kebutuhan wajib proyek mengikuti pilihan pengelola.
