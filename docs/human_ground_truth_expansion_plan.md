# Human Ground-Truth Expansion & Independent Benchmark Design Plan
## India-Specific POI Conflation: Next-Generation Evaluation Strategy

**Project:** India-Specific POI Conflation
**Scope:** BBMP, Bengaluru, Karnataka, India
**Document Reference:** `docs/human_ground_truth_expansion_plan.md`
**Milestone:** M18.2
**Date:** 2026-11-26
**Status:** Approved Research & Annotation Protocol (Design Specification Only — No Data Modified)

---

## 1. Executive Overview & Strategic Motivation

The Milestone 18.1 evaluation integrity audit demonstrated that the India-Specific POI Conflation system achieves excellent computational and structural isolation across its partitions. However, the empirical credibility of its evaluation is constrained by the small scale and composition of its ground truth:
- Only **51 pure human-reviewed pairs** across the entire project (`view_gold_human.parquet`).
- Exactly **18 binary labeled pairs** in the held-out test set (`test_features.parquet`), of which only **13 are human-verified** and **5 are AI-adopted**.
- **Extreme bimodality** with zero hard decision-boundary negatives ($P \in [0.10, 0.90]$).
- **Zero native Kannada-script pairs** in the held-out test set and zero native Kannada script in the 550-pair operational pool.

The core guiding principle of this expansion plan is:
> **We are not trying to obtain a better score. We are trying to obtain a score that deserves to be trusted.**

This document specifies an actionable, statistically grounded, and leakage-safe roadmap to expand the repository's human ground truth from 51 pairs to a production-grade benchmark of **1,000+ rigorously annotated pairs**, featuring stratified challenge suites, dedicated native Indic-language slices, and strict double-blind adjudication protocols.

---

## 2. Baseline Inventory & Audit Grounding

All expansion planning is anchored in the verified empirical baseline established during the M18.1/M18.2 reconciliations:

### Current Benchmark Composition (Mutually Exclusive Baseline)

$$\text{Total Operational Pool (550)} = \text{Binary Labeled (92)} + \text{Non-Binary Labeled (8)} + \text{Unannotated Queue (450)}$$

```
+---------------------------------------------------------------------------------+
|               CURRENT OPERATIONAL CANDIDATE POOL (550 PAIRS)                    |
+---------------------------------------------------------------------------------+
  |                                                              |
  |-- UNANNOTATED ACTIVE LEARNING POOL: 450 pairs (10 strata x 45 pairs)         |
  |                                                              |
  v                                                              v
+---------------------------------------+      +----------------------------------+
| BINARY LABELED PAIRS (92)             |      | NON-BINARY TARGETS (8)           |
| - 51 Human Verified / Adjudicated     |      | - 5 UNCERTAIN (AI consensus)     |
|   * 20 Dual-Reviewed (13 M, 7 NM)     |      | - 3 NEEDS_ADJUDICATION (AI/Hum)  |
|   * 31 Single-Reviewed (30 M, 1 NM)   |      +----------------------------------+
| - 41 AI Consensus Adopted (10 M, 31 NM|
+---------------------------------------+
```

### Partition Distribution of Current Binary Ground Truth:
- **Train Partition ($N=49$):** 26 MATCH, 23 NON_MATCH (23 Human-verified, 3 Human-adjudicated, 23 AI-adopted).
- **Validation Partition ($N=25$):** 15 MATCH, 10 NON_MATCH (12 Human-verified, 13 AI-adopted).
- **Held-Out Test Partition ($N=18$):** 12 MATCH, 6 NON_MATCH (11 Human-verified, 2 Human-verified NM, 5 AI-adopted).

---

## 3. Stratified Evaluation Taxonomy: 15 POI Challenge Strata

Standard random sampling yields overwhelming numbers of easy negatives (distant POIs with disparate names) and easy positives (exact duplicate brand names). To rigorously challenge pairwise classifiers and graph resolvers, candidates must be sampled across **15 distinct evaluation strata**:

| Strata ID | Stratum Name | Specific Target Failure Mode | Targeted Sampling Method | Required Annotator Evidence | Permitted Labels | Real-World Prevalence |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: |
| **S-01** | Straightforward True Matches | Catastrophic false-negative drop of obvious duplicates | Spatial distance $\le 15\text{m}$, exact normalized name match | Names, categories, address locality, street alignment | `MATCH`, `PARENT_CHILD` | High (Urban cores) |
| **S-02** | Same-Brand Hard Negatives | Merging distinct branches of the same chain across an arterial road | Same brand name, spatial distance $25\text{m} - 80\text{m}$ | Building footprints, street numbers, road centerline separation | `NON_MATCH`, `UNCERTAIN` | Moderate (Dense retail) |
| **S-03** | Shared Address / Building | Conflating distinct businesses inside a common commercial complex | Distinct names, identical address / building coordinates ($d \le 10\text{m}$) | Commercial unit numbers, suite tags, category distinction | `NON_MATCH`, `PARENT_CHILD` | Very High (Bengaluru) |
| **S-04** | ATM vs. Bank Branch | Illegitimately collapsing an ATM kiosk into the bank branch | Brand match, category conflict (`bank` vs `atm`), $d \le 30\text{m}$ | Primary service tags, operator tags, dedicated kiosk presence | `PARENT_CHILD`, `NON_MATCH` | Common |
| **S-05** | Shared Honorific Disjoint Brand | Merging distinct businesses prefixed with *Sri*, *Hotel*, *Dr.* | Shared prefix (*Sri*, *Dr.*), distinctive token Jaccard $\le 0.30$ | Brand core tokens, trade descriptors, signage evidence | `NON_MATCH`, `REVIEW` | Very High (Karnataka) |
| **S-06** | Abbreviations & Suffix Variants | Missing true matches due to corporate acronyms (e.g. *SBI* vs *State Bank of India*) | Acronym containment, token length ratio $\ge 2.0$, $d \le 40\text{m}$ | Acronym expansion dictionaries, phone numbers, website URLs | `MATCH`, `NON_MATCH` | High |
| **S-07** | Kannada-to-Latin Transliteration | Inability to reconcile native Kannada script with English signage | OSM `name:kn` present, Overture Latin, Soundex Indic sim $\ge 0.70$ | Phonetic transcription tables, ISO 15919 transliteration | `MATCH`, `NON_MATCH` | 12.7% of OSM |
| **S-08** | Kannada-to-Kannada Matching | Kannada script spelling variations (e.g. halant/virama differences) | Dual Kannada script strings, edit distance $\le 2$ characters | Unicode normalization, phonetic pronunciation | `MATCH`, `NON_MATCH` | Low (Rare in Overture) |
| **S-09** | English Lexical Variations | Transposed word order, punctuation differences (e.g. *Moplah's* vs *Moplahs*) | Token sort ratio $\ge 0.85$, exact match false, $d \le 30\text{m}$ | Legal trade names, GSTIN registrations if available | `MATCH`, `NON_MATCH` | High |
| **S-10** | Collocated Retail Facilities | Conflating a pharmacy or cafe located inside a supermarket | Spatial distance $\le 10\text{m}$, category retail vs food/health | In-store concession evidence, distinct checkout counters | `PARENT_CHILD`, `NON_MATCH` | High (Malls) |
| **S-11** | Campus / Tech Park Containers | Collapsing a tenant company into the IT park campus entity | Tenant POI inside tech park boundary polygon ($d \le 100\text{m}$) | Land registry polygon, campus directory boards | `PARENT_CHILD`, `NON_MATCH` | High (Outer Ring Rd) |
| **S-12** | Spatially Close Unrelated POIs | False-positive merges induced by spatial proximity alone | Distinct names ($JW \le 0.40$), spatial displacement $\le 15\text{m}$ | Primary business activities, street side | `NON_MATCH` | Extremely High |
| **S-13** | Spatially Distant True Matches | True duplicates displaced by inaccurate mobile GPS fixes | Exact brand match, displacement $50\text{m} - 120\text{m}$ | Road network topology, entrance vs centroid coordinates | `MATCH`, `NON_MATCH` | Moderate |
| **S-14** | Category Conflict Matching | Mismatched taxonomy for identical business (*cafe* vs *restaurant*) | High name similarity ($JW \ge 0.90$), incompatible taxonomy classes | Operational menu, secondary tags, seating availability | `MATCH`, `NON_MATCH` | High |
| **S-15** | Ambiguous Edge Cases | True unresolvable ambiguity requiring human consensus | Competing candidate ties ($\Delta P \le 0.05$), contradictory tags | Historical imagery, multiple web directories | `NEEDS_ADJUDICATION` | Low |

---

## 4. Formal Annotation Ontology

To prevent loss of semantic fidelity, annotators must adhere to a strict, 5-class closed ontology. Converting hierarchical or uncertain relationships into simple binary labels is strictly prohibited.

```
                            +---------------------------------+
                            |     EVALUATION LABEL ONTOLOGY   |
                            +---------------------------------+
                                             |
         +--------------------+--------------+--------------------+--------------------+
         |                    |                                   |                    |
         v                    v                                   v                    v
+-----------------+  +-----------------+                 +-----------------+  +-----------------+
|      MATCH      |  |    NON_MATCH    |                 |   PARENT_CHILD  |  |    UNCERTAIN    |
| Identical POI   |  | Distinct POIs   |                 | Facility inside |  | Insufficient    |
| real-world      |  | independent     |                 | container       |  | ground evidence |
| physical entity |  | commercial unit |                 | establishment   |  | to decide       |
+-----------------+  +-----------------+                 +-----------------+  +-----------------+
                                                                                       |
                                                                                       v
                                                                              +-----------------+
                                                                              | NEEDS_          |
                                                                              | ADJUDICATION    |
                                                                              | Expert dispute  |
                                                                              +-----------------+
```

### Label Definitions & Boundary Rules:
1. **`MATCH` (True Equivalence):**
   - The two source records represent the **same real-world physical establishment** at the same location.
   - Merging these records produces a single, coherent canonical entity.
   - Minor coordinate displacement ($<50\text{m}$) attributable to centroid vs entrance differences is permitted if identity is certain.
2. **`NON_MATCH` (Distinct Entities):**
   - The two source records represent **distinct, independently operated establishments**.
   - Collocated businesses (e.g. *Dr. Batra's* next to *Subway*) must be labeled `NON_MATCH`.
   - Distinct branches of the same chain (e.g. *HDFC Bank Indiranagar 100ft Rd* vs *HDFC Bank Indiranagar CMH Rd*) must be labeled `NON_MATCH`.
3. **`PARENT_CHILD` (Containment / Facility Hierarchy):**
   - One POI physically operates **inside or as a sub-facility of the other**, but retains separate functional identity.
   - Mandatory Examples: ATMs inside bank branches; branded food courts inside shopping malls; software firms inside tech parks.
   - *Rule:* **`PARENT_CHILD` must NEVER be labeled as `MATCH`**. Collapsing an ATM into a bank branch destroys entity taxonomy.
4. **`UNCERTAIN` (Insufficient Evidence):**
   - Public web, map imagery, and source tag evidence are insufficient to confirm or deny equivalence.
   - Used when both records possess generic names without phone numbers or unit addresses.
5. **`NEEDS_ADJUDICATION` (Contradictory / Disputed Evidence):**
   - Available evidence contains direct contradictions (e.g. identical phone number and name, but historical imagery shows business relocated $200\text{m}$ away). Requires senior adjudicator review.

---

## 5. Double-Blind Human Annotation Protocol

To eliminate confirmation bias, human annotation must follow a pre-registered, double-blind protocol:

```
+-----------------------------------------------------------------------------------+
|                           DOUBLE-BLIND ANNOTATION FLOW                            |
+-----------------------------------------------------------------------------------+
                                          |
                      +-------------------+-------------------+
                      |                                       |
                      v                                       v
          +-----------------------+               +-----------------------+
          |     ANNOTATOR A       |               |      ANNOTATOR B      |
          | - Blind to model prob |               | - Blind to model prob |
          | - Inspects attributes |               | - Inspects attributes |
          | - Records decision    |               | - Records decision    |
          +-----------------------+               +-----------------------+
                      |                                       |
                      +-------------------+-------------------+
                                          |
                                          v
                              +-----------------------+
                              |   AGREEMENT CHECK     |
                              +-----------------------+
                                    |           |
                        Concordant  |           | Disagreement
                                    v           v
                    +--------------------+  +--------------------+
                    |  ACCEPTED LABEL    |  | SENIOR ADJUDICATOR |
                    |  Dual-Verified     |  | - Reviews evidence |
                    |  Provenance        |  | - Final decision   |
                    +--------------------+  +--------------------+
```

### Protocol Specifications:
1. **Model Blindness:** Annotators must never see model prediction scores, LightGBM feature values, or proposed pipeline dispositions. The annotation UI presents only raw source metadata and map imagery.
2. **Evidence Inspection Sequence:** Annotators must evaluate records in this mandatory order:
   - *Stage 1:* Primary and alternate names, trade descriptors, and corporate aliases.
   - *Stage 2:* Spatial displacement, street alignment, and building footprint layout.
   - *Stage 3:* Category compatibility and operational service descriptions.
   - *Stage 4:* Secondary verification (phone numbers, websites, unit/suite identifiers).
3. **Dual Annotation Mandate:**
   - 100% of candidate pairs in the locked test pool and targeted challenge set must undergo dual independent review.
   - Development/training pool pairs may receive single review if name and coordinates are unambiguous.
4. **Disagreement Adjudication:**
   - When Annotator A and Annotator B disagree, the pair is routed to a third Senior Adjudicator.
   - The adjudicator's decision, rationale, and timestamps are recorded immutably in `adjudication_ledger.parquet`.
5. **Provenance Tracking:** Every record must preserve: `annotator_id_1`, `annotator_id_2`, `adjudicator_id`, `consensus_type` (`UNANIMOUS`, `ADJUDICATED`), and `evidence_hash`.

---

## 6. Sample-Size Strategy & Statistical Power Architecture

Claiming high-confidence performance bounds requires matching sample sizes to desired confidence interval widths.

### Illustrative Wilson 95% Confidence Interval Widths ($w = \text{Upper} - \text{Lower}$):

| Sample Size ($N$) | Assumed Success Rate ($k/n$) | Wilson 95% Interval | Interval Width ($w$) | Minimum Proven Performance |
| :---: | :---: | :---: | :---: | :---: |
| **$N = 18$ (Current Test)** | $100\%$ ($18/18$) | $[0.8241, 1.0000]$ | $0.1759$ | **$\ge 82.4\%$** (Underpowered) |
| **$N = 50$** | $95\%$ ($48/50$) | $[0.8654, 0.9890]$ | $0.1236$ | $\ge 86.5\%$ |
| **$N = 100$** | $95\%$ ($95/100$) | $[0.8882, 0.9785]$ | $0.0903$ | $\ge 88.8\%$ |
| **$N = 200$** | $95\%$ ($190/200$) | $[0.9104, 0.9726]$ | $0.0622$ | $\ge 91.0\%$ |
| **$N = 300$** | $95\%$ ($285/300$) | $[0.9192, 0.9695]$ | $0.0503$ | $\ge 91.9\%$ |
| **$N = 500$** | $95\%$ ($475/500$) | $[0.9272, 0.9659]$ | $0.0387$ | $\ge 92.7\%$ |
| **$N = 1,000$** | $95\%$ ($950/1000$) | $[0.9347, 0.9619]$ | $0.0272$ | $\ge 93.5\%$ |

### Recommended Phased Expansion Targets:

```
Phase 1 Target (Minimal Defensible Expansion):  N = 300 pairs
  - Annotate 208 unannotated candidate pairs from active pool
  - Re-annotate 92 current pairs under dual-blind protocol
  - Yields +/- 5.0% margin of error on test metrics

Phase 2 Target (Industrial Production Benchmark): N = 1,000 pairs
  - Complete annotation of all 450 unannotated pool pairs
  - Sample 550 new pairs from high-density BBMP corridors & review queues
  - Yields +/- 2.7% margin of error on test metrics
```

### Proposed Allocation Across Dataset Partitions:

| Benchmark Partition | Phase 1 Allocation ($N=300$) | Phase 2 Allocation ($N=1,000$) | Annotation Protocol | Primary Objective |
| :--- | :---: | :---: | :--- | :--- |
| **Train Pool** | 120 pairs | 400 pairs | Single review + 20% dual audit | Model re-training with hard negatives |
| **Validation Pool** | 60 pairs | 200 pairs | Dual review | Hyperparameter & threshold tuning |
| **Locked Test Pool** | **80 pairs** | **250 pairs** | **100% Dual-Blind Review** | **Final independent evaluation** |
| **Targeted Challenge Slice** | 40 pairs | 150 pairs | 100% Dual-Blind Review | Stress-testing specific failure modes |
| **Indic Multilingual Slice** | **Special (See §8)** | **Special (See §8)** | Dual native-speaker review | Validating Kannada-Latin matching |

---

## 7. Active-Learning Sampling Strategy for Candidate Pool

The repository already holds **450 unannotated candidate pairs** in `data/processed/benchmark/operational/operational_benchmark_full_pool.csv`. Inspection during M18.2 confirmed that these 450 pairs are pre-stratified into 10 strata (45 pairs each), with spatial distances ranging from $1.07\text{m}$ to $1,840.08\text{m}$ (mean $113.21\text{m}$).

### Triage of the 450-Pair Active Pool:
1. **Immediate High-Value Candidates (180 pairs):**
   - `HIGH_DENSITY_HOTSPOTS` (45 pairs): Evaluates dense commercial adjacencies.
   - `CLOSE_SPATIAL_DISTINCT_NAMES` (45 pairs): Rich source of hard collocated negatives.
   - `CATEGORY_ADJACENCY` (45 pairs): Exposes taxonomy ambiguity.
   - `MULTI_STRATEGY_OVERLAP` (45 pairs): Resolves competing blocking strategies.
2. **Intermediate Candidates (135 pairs):**
   - `PHONETIC_VARIANTS` (45 pairs): Evaluates Soundex Indic robustness.
   - `MISSING_OR_GENERIC_NAME` (45 pairs): Tests safeguard prohibitions on empty names.
   - `SPATIAL_CLUSTER_RESIDUAL` (45 pairs): Edge cases from spatial DBSCAN clustering.
3. **Supplementary Candidates (135 pairs):**
   - `EXACT_NAME_MATCH` (45 pairs): Obvious true positives and distant brand collisions.
   - `LARGE_DISTANCE_CANDIDATES` (45 pairs): Tests distance cutoffs ($d > 500\text{m}$).
   - `KANNADA_TRANSLITERATION` (45 pairs): Evaluates Latin-transliterated names (requires supplementation with native script).

### Sampling from Operational Review Queue:
To capture real-world boundary cases, an additional **200 pairs** will be sampled directly from `data/processed/review/prioritized_unresolved_queue.parquet`:
- **P1_CRITICAL (29 pairs):** 100% census annotation of all critical unresolved pairs.
- **P2_HIGH (100 pairs):** Stratified sample of borderline probabilities ($P \in [0.45, 0.65]$).
- **P3_MEDIUM (71 pairs):** Stratified sample across distance bands ($15\text{m} - 50\text{m}$).

---

## 8. Dedicated Indic-Language (Kannada) Benchmark Design

The M18.1/M18.2 audit confirmed that the current held-out test set contains **0 native Kannada pairs**, and the 550-pair operational pool contains **0 native Kannada unicode characters**.

To provide genuine empirical proof of multilingual conflation, a dedicated Indic benchmark slice must be constructed directly from raw OSM and Overture records.

```
       +---------------------------------------------------------------+
       |             INDIC (KANNADA) BENCHMARK EXTRACTION              |
       +---------------------------------------------------------------+
                                       |
         +-----------------------------+-----------------------------+
         |                                                           |
         v                                                           v
+-------------------------------+                           +-------------------------------+
| OSM RAW SOURCE RECORDS        |                           | OVERTURE RAW PLACES           |
| 6,212 POIs with 'name_kn' tag |                           | 400 POIs with Kannada primary |
| 24 POIs with Kannada primary  |                           | 197,420 Latin Places          |
+-------------------------------+                           +-------------------------------+
         |                                                           |
         +-----------------------------+-----------------------------+
                                       |
                                       v
                    +-------------------------------------+
                    |       TARGETED SPATIAL BLOCKING     |
                    | H3 Resolution 9 (radius ~100m)      |
                    +-------------------------------------+
                                       |
                                       v
                    +-------------------------------------+
                    |     150-PAIR KANNADA BENCHMARK      |
                    | - 50 Cross-Script (Kannada - Latin) |
                    | - 50 Transliterated Brand Matches   |
                    | - 50 Kannada Collocated Negatives   |
                    +-------------------------------------+
```

### Dedicated Indic Benchmark Composition ($N=150$):
1. **Cross-Script True Matches (50 pairs):**
   - Pairings where OSM provides native Kannada (`name_kn`) and Overture provides English/Latin (`name_primary`).
   - Example: OSM `ವಿದ್ಯಾರ್ಥಿ ಭವನ` vs. Overture `Vidyarthi Bhavan` ($d \le 30\text{m}$).
2. **Transliterated Hard Negatives (50 pairs):**
   - Collocated businesses in commercial areas where both names use Kannada or transliterated Kannada, but represent distinct shops.
   - Example: `ಶ್ರೀ ಗಣೇಶ್ ಮೆಡಿಕಲ್ಸ್` (Sri Ganesh Medicals) vs. `ಶ್ರೀ ಗಣೇಶ್ ಜ್ಯೂಸ್ ಸೆಂಟರ್` (Sri Ganesh Juice Center).
3. **Phonetic & Dialectal Variants (50 pairs):**
   - Lexical variations involving Kannada vowels, halant, and aspirates (e.g. *Bhavan* vs *Bhavana*; *Bengaluru* vs *Bangalore*).

### Annotation Requirements for Indic Slice:
- All annotators for this slice must be fluent native or professional Kannada readers.
- Transliteration accuracy must be verified against ISO 15919 standards.
- Labeling must distinguish exact lexical matches from semantic translation equivalents.

---

## 9. Annotation Quality Control & Inter-Annotator Agreement

Label accuracy cannot be assumed; it must be monitored mathematically throughout the annotation campaign.

### Inter-Annotator Agreement Framework:
1. **Cohen's Kappa ($\kappa$) Calculation:**
   $$\kappa = \frac{P_o - P_e}{1 - P_e}$$
   - Where $P_o$ is observed agreement and $P_e$ is hypothetical chance agreement.
   - **Quality Threshold:** Annotation batches must achieve **$\kappa \ge 0.85$** across binary decisions and **$\kappa \ge 0.75$** across the 5-class ontology.
2. **Handling Class Imbalance (Prevalence Paradox):**
   - Under heavy class imbalance, Cohen's kappa can be artificially suppressed.
   - The quality framework mandates reporting **Gwet's $AC_1$** and positive/negative specific agreement alongside Cohen's kappa.
3. **Drift & Fatigue Audits:**
   - Injecting 5% gold control pairs (known high-consensus pairs) blindly into annotation queues to detect annotator drift or fatigue.
   - Any annotator falling below 95% agreement on control pairs is paused and retrained.

---

## 10. Leakage-Safe Dataset Architecture & Manifest Management

Adding new annotations must never contaminate existing evaluation assets or invalidate historical baselines.

### Architecture Rules:
1. **Bipartite Connected-Component Locking:**
   - Candidate pairs are grouped into connected components before splitting.
   - If a new candidate pair shares an OSM or Overture entity with any pair in the `Locked Test Pool`, it **MUST be assigned to the Test Pool** or discarded. It can never be added to Training.
2. **Immutable Test Manifests:**
   - Once locked, the final test set manifest (`test_benchmark_manifest_v2.json`) is cryptographically hashed (SHA-256).
   - Test manifests are checked into version control and marked read-only.
3. **Zero Test Set Retraining:**
   - The test partition is reserved strictly for evaluation. Test errors must never be used to hand-tune individual feature weights or rules.

---

## 11. Corrective Action Register (Audit & Evaluation Methodology)

This register defines the required corrective actions resulting from Milestone 18.1 and 18.2 findings, clearly separating completed documentation fixes from future engineering actions:

| Issue ID | Finding / Limitation | Severity | Required Corrective Action | Code Change? | Annotation Needed? | Completion Criteria | Status |
| :---: | :--- | :---: | :--- | :---: | :---: | :--- | :---: |
| **CAR-01** | Test evaluation underpowered ($N=18$) | **HIGH** | Expand human ground-truth test set to minimum $N \ge 80$ ($N \ge 250$ in Phase 2). | No | **YES** | Wilson 95% interval width $\le 0.05$. | **PLANNED** |
| **CAR-02** | Zero native Kannada pairs in test | **HIGH** | Curate dedicated 150-pair Indic evaluation slice from raw OSM/Overture data. | No | **YES** | 50 verified cross-script pairs evaluated. | **PLANNED** |
| **CAR-03** | Lack of hard decision-boundary negatives | **HIGH** | Inject collocated same-brand & shared-address negatives into test set. | No | **YES** | At least 30 negative pairs with $JW \ge 0.80$ in test. | **PLANNED** |
| **CAR-04** | Benchmark total reported as 588 vs 550 | **MEDIUM** | Reconcile audit documentation to reflect true 550 pool size ($92 + 8 + 450$). | No | No | Exact arithmetic equality in M18.1 report. | **COMPLETED** |
| **CAR-05** | M16.1 vs M17.1 graph snapshot ambiguity | **MEDIUM** | Author separate snapshot tables for physical disk vs analytical re-evaluation. | No | No | Clear distinction in M18.1 Section 10. | **COMPLETED** |
| **CAR-06** | Pairwise classifier vs graph conflation | **MEDIUM** | Explicitly distinguish classifier metrics from end-to-end graph resolution. | No | No | Clarified throughout M18.1 and expansion plan. | **COMPLETED** |
| **CAR-07** | Broad "zero possible leakage" claims | **LOW** | Scope leakage claims to completed structural checks (pair, entity, component). | No | No | Section 4 updated with precise taxonomy. | **COMPLETED** |
| **CAR-08** | Incomplete Wilson CI specifications | **LOW** | Include explicit numerators and denominators ($k/n$) for all intervals. | No | No | Section 5 updated with exact counts. | **COMPLETED** |

---

## 12. Delivery & Transition Sign-Off

This document establishes the official evaluation standard for future milestones. With this framework, subsequent annotation campaigns can systematically elevate the repository's evaluation integrity to match its exceptional software architecture.

**Author:** Independent Technical Evaluation Auditor
**Milestone:** M18.2
**Approved For:** Future Implementation & Active Learning Milestones
