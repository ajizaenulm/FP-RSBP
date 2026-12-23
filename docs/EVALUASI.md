# Hasil evaluasi pembentukan dan ketahanan tim

## Pertanyaan dan data

Dimas dan Eka dapat membuat sistem informasi perpustakaan bersama. Jika Eka absen, Dimas masih menguasai SQL dan pengujian. Pekerjaan Python perlu diambil alih oleh orang lain. Farhan dapat masuk sebagai pengganti. Jika ia sudah ditugaskan sejak awal, ketiga keahlian tetap tersedia ketika salah satu anggota absen.

| Kelompok untuk proyek yang sama | Anggota minimum | Tim dengan cadangan keahlian |
|---|---|---|
| 6 karyawan, 38 dari 56 kombinasi lengkap | Dimas dan Eka, W = 2/3. Dua pasangan lain setara. | Dimas, Eka dan Farhan, W = 1. |
| 15 karyawan, 1.405 dari 1.940 kombinasi lengkap | Nanda sendiri, W = 0. | Andi, Dimas dan Nanda, W = 1. Ada 19 tim tiga orang yang setara. |

Nama merupakan alias fiktif. Proyek perpustakaan memakai tiga kebutuhan project:demo yang sudah ada. Nilai 2/3 berarti dua dari tiga keahlian masih tersedia. Persentase tersebut tidak mengukur kemajuan proyek.

Data pekerjaan berasal dari ESCO v1.2.1. Penyaringan kelompok ISCO 25 dan 35 menghasilkan 97 pekerjaan TIK dan 5.959 relasi pekerjaan ke kompetensi, terdiri dari 2.287 essential dan 3.672 optional. Ada 1.158 kompetensi langsung dan 167 konsep induk tambahan. Lihat [audit](audit.json) dan [25 baris duplikat](../data/clean/duplicates.csv). Saat URI berulang, proses memilih tanggal perubahan terbaru dan memakai urutan baris untuk mengatasi tanggal sama. Lima kompetensi langsung tanpa skillType dipertahankan.

Graf juga berisi tiga proyek, 15 kandidat, 75 penilaian untuk lima kompetensi, delapan tim dan 16 skenario sintetis. Setiap kandidat memiliki catatan ketersediaan di setiap skenario. Rekomendasi bergantung pada penguasaan yang tercatat, bukan sekadar keterkaitan kompetensi dengan suatu pekerjaan.

## Metode dan hasil pencarian

Untuk kebutuhan tertentu, H menghitung anggota hadir yang menguasainya dan U menghitung anggota hadir yang belum dinilai. Anggota yang sedang belajar belum dianggap penyedia. C adalah proporsi kebutuhan dengan H minimal satu. W adalah nilai C terendah setelah setiap anggota aktif dikeluarkan satu per satu. Pencarian menyaring tim dengan C awal sebesar satu, kemudian membandingkan ukuran dan W. Prioritas jumlah anggota minimum mengutamakan tim terkecil lalu W tertinggi. Prioritas cadangan keahlian mengutamakan W tertinggi lalu tim terkecil. Kode kandidat menentukan urutan tampilan jika kedua kriteria sama.

| Anggota | Kombinasi | C = 1 | C = W = 1 |
|---|---:|---:|---:|
| 1 | 15 | 1 | 0 |
| 2 | 105 | 31 | 0 |
| 3 | 455 | 271 | 19 |
| 4 | 1.365 | 1.102 | 255 |
| Total | 1.940 | 1.405 | 274 |

Kandidat N sendiri mencapai W = 0. A, D, N dan D, E, F adalah dua contoh dari 19 tim tiga orang dengan W = 1. Hasil ini berlaku untuk seluruh kandidat pada project:demo saat semua tersedia. Contoh D, E, F dalam proposal memperlihatkan mekanisme cadangan dalam lingkup lebih kecil.

## Graf dukungan

Satu sisi menghubungkan anggota aktif dan kompetensi wajib yang dikuasainya. Derajat kompetensi sama dengan jumlah penyedia. Semua kebutuhan, termasuk simpul terisolasi, masuk dalam hitungan komponen terhubung.

| Tim dan kondisi | Python | SQL | Pengujian | Sisi | Komponen | C |
|---|---:|---:|---:|---:|---:|---:|
| D, E lengkap | 1 | 2 | 1 | 4 | 1 | 3/3 |
| D, E saat E absen | 0 | 1 | 1 | 2 | 2 | 2/3 |
| D, E, F lengkap | 2 | 2 | 2 | 6 | 1 | 3/3 |
| D, E, F saat E absen | 1 | 1 | 2 | 4 | 1 | 3/3 |

Saat E absen dari tim D dan E, Python menjadi simpul terisolasi. Pada kelompok enam karyawan, A atau F dapat memulihkan Python. Pada kelompok 15 karyawan, pilihannya menjadi A, F, H, M atau N. Jika F sejak awal ada di tim, F tetap menyediakan Python. Lihat [hasil graf per konteks](networks.json).

## Validasi

- [Hasil tes](pytest.txt) menunjukkan 84 tes lulus termasuk antarmuka, simulasi, batas tim dan kesesuaian struktur data.
- [Log Neo4j](neo4j.txt) mencatat 1.879 simpul dan 10.769 relasi. Sembilan pemeriksaan integritas menghasilkan nol pelanggaran. Sebanyak 96 pencarian pada tiga proyek, 16 skenario dan dua mode memberi hasil sama lewat Neo4j maupun JSON. Identitas penyedia dan anggota belum dinilai juga sama untuk 128 kombinasi tim dan skenario.
- [HermiT](hermit.txt) menyimpulkan 390 dukungan dari 912 pemeriksaan. Cakupan di [128 konteks](ontology.csv) sama dengan hasil Python. Dua uji dengan konflik kelas dan nilai fungsional terdeteksi sesuai harapan.
- [Tiga puluh kasus acuan](../tests/golden.csv) masing-masing memiliki tiga label. Seluruh [90 prediksi](predictions.csv) cocok. Jumlah label per kelas adalah 12 dengan cadangan, 33 penyedia tunggal, 13 penyedia tunggal dengan calon cadangan yang belum dinilai, 14 belum terkonfirmasi dan 18 tidak tercakup. [Precision dan recall](metrics.json) per kelas mencapai 100%. Setiap kelas dibandingkan dengan gabungan kelas lain, menggunakan TP/(TP+FP) dan TP/(TP+FN). Penyebut nol menghasilkan nilai kosong.
- [Pengukuran waktu](benchmark.md) pada Linux x86_64, Python 3.12.14, AMD EPYC 9V45, 3 vCPU dan RAM 8 GiB mencatat median 8,27 ms untuk 15 kandidat pada proyek contoh. Setiap pengulangan mengukur dua mode lalu membagi durasi dengan dua. Terdapat 30 pengulangan per ukuran. Pengukuran hanya mencakup pencarian Python dengan data di memori. Waktu pemuatan basis data, penalaran OWL dan antarmuka tidak termasuk.

### Pemeriksaan integrasi lokal

- Dua basis data Neo4j kosong yang terpisah menghasilkan jumlah simpul, relasi dan hasil pencarian yang sama. Lihat [impor CSV](neo4j-csv.txt) dan [pemeriksaan kueri serta indeks](neo4j-verify.txt).
- Hasil dari modul simulasi Aji dicocokkan dengan mesin keputusan untuk 8 tim pada 16 kondisi. Pada enam kandidat, 38 dari 56 kombinasi memiliki cakupan penuh. D dan E, D dan F, serta E dan F setara untuk prioritas jumlah anggota minimum. D, E dan F mencapai W = 1.
- Untuk 15 kandidat, tim A dan D kehilangan SQL dan pengujian saat D absen. B hanya mengembalikan SQL. L dan N masing-masing dapat memulihkan keduanya. Jika sejak awal L dan N tidak tersedia, tidak ada pengganti penuh tunggal.

## Batas kesimpulan

Label sintetis disusun setelah implementasi dasar tersedia. Hasil ini menguji regresi dan konsistensi aturan. Belum ada validasi independen oleh pengguna atau evaluasi keberhasilan tim nyata. Jadwal, biaya, tingkat kemahiran dan beban kerja belum dimodelkan. W mengukur satu ketidakhadiran tambahan pada satu waktu. Pencarian seluruh kombinasi diuji hingga 15 kandidat dan batas empat anggota. Untuk studi lanjutan, kelompok dapat menetapkan label acuan bersama penilai independen sebelum menguji data baru, lalu membandingkan rekomendasi dengan keputusan pengelola proyek.
