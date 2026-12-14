# Memeriksa ontologi tim di Protégé

Buka **rsbp_team_resilience.owl** lewat File → Open pada Protégé Desktop. Versi yang diuji adalah 5.6.9. Di Entities → Classes, buka SupportCheck dan Support. Pilih Reasoner → HermiT lalu Start reasoner. Periksa individu Support hasil inferensi dan properti coversRequirement pada individu TeamScenario. Lihat [tangkapan layar](../docs/bukti/protege.png).

## Fakta dan inferensi

OWL memuat lima kompetensi yang dipakai dalam data keputusan. Katalog TIK yang lebih luas tersedia di Neo4j dan CSV. Berkas OWL dan Turtle mewakili graf RDF yang sama. Keduanya menyimpan fakta dasar dan aturan. Hasil inferensi dapat dihitung ulang.

| Fakta di Neo4j | Representasi OWL |
|---|---|
| Candidate → HAS_ASSESSMENT → Assessment → ABOUT_COMPETENCY → Competency | hasAssessment, aboutCompetency, hasStatus |
| Team → HAS_MEMBER → Candidate | hasMember |
| Team → FOR_PROJECT → Project → REQUIRES_COMPETENCY → Competency | forProject dan requiresCompetency |
| Candidate → AVAILABLE_IN → Scenario | Availability dengan availabilityOf, inScenario dan isAvailable |
| Satu kombinasi tim dan skenario | TeamScenario dengan evaluatedTeam dan activeScenario |
| Anggota, kompetensi wajib, tim dan skenario | SupportCheck dengan tautan ke Availability dan TeamScenario |

1. R1 menyimpulkan ownsCompetency dari penilaian owned.
2. R2 menyimpulkan unknownOn dari status unknown eksplisit. Dalam OWL, ketiadaan fakta masih membuka kemungkinan informasi tambahan.
3. R3 menggolongkan SupportCheck sebagai Support jika kandidat anggota tim, hadir pada skenario yang diperiksa dan menguasai kompetensi wajib proyek.
4. R4 menghubungkan TeamScenario ke kompetensi melalui coversRequirement jika ada dukungan pada tim dan skenario yang sama. Dengan demikian, dukungan pada kondisi lengkap tidak terbawa ke kondisi absen.

Python menghitung jumlah penyedia, status ketidakpastian, cakupan, ketahanan dan peringkat. Aplikasi menjalankan perhitungan ini secara langsung. HermiT dipakai secara terpisah untuk memeriksa kesesuaian inferensi.

Dari akar proyek, jalankan `python ontology/build_ontology.py` hanya jika perlu menulis ulang OWL dan TTL. Jalankan `python scripts/validate_ontology.py` untuk memeriksa kesetaraan RDF, menjalankan HermiT, membandingkan hasil dengan Python dan menyuntikkan dua konflik pada salinan di memori. Lihat [hasil per skenario](../docs/ontology.csv) dan [log inferensi](../docs/hermit.txt).
