# Pemetaan Ontologi (OWL 2 / Protégé) ke Property Graph (Neo4j 5.26)

**Penanggung Jawab:** Aji Zaenul Musthofa (`5025241065`) — Step 2 (Bagian *Object Properties*, *Domain/Range*, *Cardinality*, dan Pemetaan OWL ↔ Neo4j)  
**Acuan:** `Proposal_FP_RSBP_Pembentukan_Tim_Template_Baru.pdf` (Bab 4.1–4.3) dan `RSBP_ALL_IN_ONE.cypher` (1.879 node, 10.769 relasi)

> **Catatan Estafet `.owl`:** Dokumen ini menjadi spesifikasi teknis *Object Properties* dan pemetaan skema agar siap dimasukkan ke berkas `.owl` di Protégé tepat setelah tahap 1 (hierarki kelas & *data properties* oleh Achmad) di-merge ke `main`.

---

## 1. Pemetaan Kelas OWL ke Label Node Neo4j

Seluruh node pada Neo4j memakai label induk `:Entity` (constraint unik `entity_id` pada `n.id`), sedangkan konsep referensi ESCO berbagi label `:Concept` (index `concept_name` pada `n.name`).

| Kelas OWL (Protégé) | Label Node Neo4j | Asal Fakta | Jumlah di `RSBP_ALL_IN_ONE.cypher` | Identitas (`id` / IRI) |
| :--- | :--- | :--- | :---: | :--- |
| `Dataset` | `:Entity:Dataset` | Referensi ESCO | 1 | `dataset:esco:1.2.1:en` |
| `ISCOGroup` (`⊑ Concept`) | `:Entity:Concept:ISCOGroup` | Referensi ESCO | 23 | URI ESCO ISCO (`http://data.europa.eu/esco/isco/...`) |
| `Occupation` (`⊑ Concept`) | `:Entity:Concept:Occupation` | Referensi ESCO | 97 | URI ESCO Occupation (`http://data.europa.eu/esco/occupation/...`) |
| `Competency` (`⊑ Concept`) | `:Entity:Concept:Competency` | Referensi ESCO | 1.325 | URI ESCO Skill (`http://data.europa.eu/esco/skill/...`) |
| `SkillGroup` (`⊑ Concept`) | `:Entity:Concept:SkillGroup` | Referensi ESCO | 316 | URI ESCO SkillGroup (`http://data.europa.eu/esco/isced-f/...` / `skill/...`) |
| `Candidate` | `:Entity:Candidate` | Sintetis (`synthetic: true`) | 15 | `candidate:A` s.d. `candidate:O` |
| `Assessment` | `:Entity:Assessment` | Sintetis (`synthetic: true`) | 75 | `assessment:<A..O>:<M\|P\|Q\|R\|T>` |
| `Project` | `:Entity:Project` | Sintetis (`synthetic: true`) | 3 | `project:demo`, `project:data_model`, `project:automation` |
| `Team` | `:Entity:Team` | Sintetis (`synthetic: true`) | 8 | `team:compact`, `team:resilient`, dsb. |
| `Scenario` | `:Entity:Scenario` | Sintetis (`synthetic: true`) | 16 | `scenario:baseline`, `scenario:absent_A`..`absent_O` |
| `AvailabilityRecord` *(reifikasi OWL)* | *(properti pada relasi `AVAILABLE_IN`)* | Sintetis | *(240 relasi)* | Merepresentasikan `(Candidate, Scenario, available)` di OWL |
| `SupportContext` *(objek `Dukungan`)* | *(diturunkan dinamis via Cypher/Python)* | Turunan inferensi | *(tidak disimpan permanen)* | Merepresentasikan predikat `Dukungan(T,p,s,c,z)` melalui relasi biner |

**Total Node Operasional Neo4j:** `1 + 23 + 97 + 1.325 + 316 + 15 + 75 + 3 + 8 + 16 = 1.879 node`.

---

## 2. Spesifikasi *Object Properties* (OWL 2) & Pemetaan Relasi Neo4j

### 2.1 Relasi Referensi & Operasional Inti

| Object Property OWL | Domain | Range | Batasan Kardinalitas (OWL) | Tipe Relasi Neo4j | Properti Relasi di Neo4j | Jumlah di `RSBP_ALL_IN_ONE.cypher` |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `fromDataset` | `Concept` | `Dataset` | `= 1 Dataset` (Functional) | `FROM_DATASET` | *(kosong)* | 1.761 |
| `classifiedAs` | `Occupation` | `ISCOGroup` | `= 1 ISCOGroup` (Functional) | `CLASSIFIED_AS` | *(kosong)* | 97 |
| `broaderThan` / `hasBroader` | `Concept` | `Concept` | `>= 0 Concept` (Transitive secara taksonomi, **bukan** pewarisan penguasaan) | `BROADER` | *(kosong)* | 2.481 |
| `occupationRequires` | `Occupation` | `Competency` | `>= 1 Competency` | `REQUIRES_COMPETENCY` | `importance: "essential"\|"optional"`, `source: "ESCO 1.2.1"` | 5.959 |
| `projectRequires` (`membutuhkan`) | `Project` | `Competency` | `>= 1 Competency` (proyek kosong ditolak validasi) | `REQUIRES_COMPETENCY` | `importance: "required"`, `source: "Synthetic project owner decision"` | 11 |
| `hasEligibleCandidate` | `Project` | `Candidate` | `>= 1 Candidate` | `ELIGIBLE_CANDIDATE` | *(kosong)* | 45 |
| `forProject` (`untukProyek`) | `Team` | `Project` | `= 1 Project` (Functional) | `FOR_PROJECT` | *(kosong)* | 8 |
| `hasMember` (`beranggotakan`) | `Team` | `Candidate` | `1 <= n <= 4 Candidate` (batas prototipe) | `HAS_MEMBER` | *(kosong)* | 17 |
| `hasAssessment` (`memiliki`) | `Candidate` | `Assessment` | `>= 0 Assessment` (maks. 1 aktif per pasangan `(Candidate, Competency)`) | `HAS_ASSESSMENT` | *(kosong)* | 75 |
| `aboutCompetency` (`menilai`) | `Assessment` | `Competency` | `= 1 Competency` (Functional) | `ABOUT_COMPETENCY` | *(kosong)* | 75 |
| `hasAvailability` / `inScenario` | `Candidate` / `AvailabilityRecord` | `AvailabilityRecord` / `Scenario` | tepat 1 status eksplisit (`true`/`false`) per pasangan `(Candidate, Scenario)` | `AVAILABLE_IN` | `available: true \| false` | 240 |

**Total Relasi Operasional Neo4j:** `1.761 + 97 + 2.481 + 5.959 + 11 + 45 + 8 + 17 + 75 + 75 + 240 = 10.769 relasi`.

### 2.2 Reifikasi Objek Konteks `SupportContext` (`Dukungan`) di OWL

Sesuai Proposal Bab 4.3 (hal. 10), notasi konseptual:

```text
Anggota(T, c) AND Tersedia(c, z) AND Menguasai(c, s)
AND Membutuhkan(p, s) AND UntukProyek(T, p)
=> Dukungan(T, p, s, c, z)
```

**tidak** dimodelkan sebagai satu *object property* OWL berargumen enam, melainkan direifikasi melalui kelas `SupportContext` dengan lima *functional object properties* biner:

| Object Property OWL | Domain | Range | Kardinalitas | Peran Semantik |
| :--- | :--- | :--- | :---: | :--- |
| `supportForTeam` | `SupportContext` | `Team` | `= 1 Team` | Tim yang dievaluasi (`T`) |
| `supportForProject` | `SupportContext` | `Project` | `= 1 Project` | Proyek target (`p`) |
| `supportForCompetency` | `SupportContext` | `Competency` | `= 1 Competency` | Kebutuhan wajib yang didukung (`s`) |
| `supportedByCandidate` | `SupportContext` | `Candidate` | `= 1 Candidate` | Individu penyedia terkonfirmasi (`c`) |
| `supportInScenario` | `SupportContext` | `Scenario` | `= 1 Scenario` | Konteks ketersediaan skenario (`z`) |

---

## 3. Perbedaan Representasi OWL vs Neo4j (Penjaga Batas Semantik)

1. **Properti pada Relasi (`AVAILABLE_IN`, `REQUIRES_COMPETENCY`):**  
   Neo4j menyimpan atribut langsung pada edge (`[:AVAILABLE_IN {available: true}]`, `[:REQUIRES_COMPETENCY {importance: "required"}]`). Di OWL 2, relasi hanya biner tanpa atribut edge, sehingga `AVAILABLE_IN` dimodelkan lewat kelas reifikasi `AvailabilityRecord` (`hasAvailabilityRecord`, `forScenario`, data property `isAvailable`), sedangkan kebutuhan pekerjaan vs kebutuhan proyek dipisahkan menjadi `occupationRequires` dan `projectRequires`.
2. **Pemisahan Fakta Referensi vs Fakta Sintetis:**  
   Kelas `Occupation`, `Competency`, `ISCOGroup`, dan `SkillGroup` (`Concept`) bersifat *disjoint* dengan `Candidate`, `Assessment`, `Project`, `Team`, dan `Scenario`. Pada Neo4j, setiap fakta sintetis ditandai `synthetic: true` dan fakta ESCO ditautkan ke `dataset:esco:1.2.1:en` lewat `FROM_DATASET`.
3. **Open-World Semantics vs Evaluasi Operasional:**  
   Di Protégé/OWL, ketiadaan penilaian terhadap `(Candidate, Competency)` tidak menyimpulkan ketidakmampuan (*open-world*). Pada Neo4j & Python (`src/simulation.py`, `src/network_eval.py`), ketiadaan penilaian atau `status = "unknown"` dihitung eksplisit ke dalam variabel `U` (Tabel 3 Proposal), terpisah dari `H` (`status = "owned"`).
4. **Agregasi & Enumerasi Tidak Diasumsikan Berjalan di OWL:**  
   Menghitung `H` (penyedia berbeda berdasarkan identitas unik `Candidate.id`), `U`, `C(p,T)`, `W(p,T)`, enumerasi 1.940 kombinasi, dan simulasi ketidakhadiran dijalankan secara eksplisit di Cypher/Python. Hasil turunan tidak disimpan sebagai fakta aktif permanen di Neo4j agar perubahan skenario tidak meninggalkan residu status lama.
