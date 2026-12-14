# Folder Ontologi (Protégé / OWL 2)

Folder ini berisi ontologi operasional proyek dalam format OWL 2 RDF/XML dan Turtle beserta skrip pembangun dan dokumentasi validasinya:

- [rsbp_team_resilience.owl](rsbp_team_resilience.owl) — Ontologi OWL 2 (18 kelas, reifikasi `Availability`/`TeamScenario`/`SupportCheck`/`Support`, 4 aturan SWRL R1–R4) siap dibuka di Protégé Desktop 5.6.9 dengan reasoner HermiT.
- [rsbp_team_resilience.ttl](rsbp_team_resilience.ttl) — Representasi Turtle dengan graf RDF yang setara.
- [build_ontology.py](build_ontology.py) — Generator deterministik berkas `.owl` dan `.ttl`.
- [VALIDASI.md](VALIDASI.md) — Panduan pemeriksaan HermiT di Protégé, pemetaan properti aktual, dan penjelasan aturan SWRL R1–R4.
- [owl_neo4j_mapping.md](owl_neo4j_mapping.md) — Dokumentasi rancangan pemetaan kelas dan *Object Properties* OWL 2 ke Property Graph Neo4j 5.26.

Kelas `AvailabilityRecord` pada rancangan awal direalisasikan sebagai `Availability` (`availabilityOf`, `inScenario`, `isAvailable`), sedangkan objek `SupportCheck` terhubung ke `TeamScenario` sehingga hanya pemeriksaan yang memenuhi R3 menjadi `Support` dan R4 mengikat hasil cakupan pada pasangan tim–skenario tanpa membawa status lama ke skenario absen.
