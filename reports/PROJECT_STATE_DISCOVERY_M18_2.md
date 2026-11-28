# Project State Discovery & Verified Master Inventory
## India-Specific POI Conflation: M18.2 Baseline to Delivery

**Date:** 2026-11-28  
**Repository:** `India_Specific_POI_Conflation`  
**Working Directory:** `/Users/sushantydv01/Desktop/India_Specific_POI_Conflation`  
**Primary Branch:** `main`  
**Baseline Git Commit:** `32ddafaacca0999d3d5ed3f9e37502badbe869f5`  
**Committer Identity:** `Sushant Yadav <sushantydv01@users.noreply.github.com>`  
**Automated Test Suite Status:** **235 passed, 14 warnings in 21.78s (100% pass rate)**  

---

## 1. Verified Repository State

### 1.1 Git Working Tree & Preflight
- **Clean Working Tree:** Tracked files clean of modifications.
- **Untracked Historical Preservation:**
  - `reports/REPOSITORY_CLEANUP_AND_REORGANIZATION_PLAN.md` (preserved)
  - `reports/REPOSITORY_STRUCTURE_AND_FILE_PURPOSE_AUDIT.md` (preserved)
- **Target Absent Files:** `.DS_Store` absent from root, `src/`, `data/`.

### 1.2 Directory Asset Counts
| Directory | Total Files | Status / Primary Contents |
| :--- | :---: | :--- |
| `src/poi_conflation/` | 171 | Complete modular pipeline package (ingestion, blocking, features, matching, graph, incremental, validation, analysis) |
| `tests/` | 52 | 235 passing unit, integration, safeguard, and audit tests |
| `data/` | 54 | Raw GeoParquet, canonical exports, H3 indices, operational benchmarks, features |
| `reports/` | 100 | M0–M18.1 milestone reports, audit summaries, figures, visual maps |
| `docs/` | 28 | Technical architecture guides, ADRs, operations guide, ground-truth expansion plan |
| `scripts/` | 48 | Standalone execution and evaluation utilities with `sys.path` bootstrapping |
| `configs/` | 5 | Pinned configurations (matching, logging, BBMP boundary, pipeline settings) |
| `models/` | 4 | Serialized LightGBM model, training metadata, schemas |

---

## 2. Completed Milestones vs. Actual Status

| Milestone | Historical Description | Actual Verified Status in Code & Data |
| :--- | :--- | :--- |
| **M0–M2** | Scoping, BBMP boundary ingestion, baseline setup | **COMPLETE AND VERIFIED.** Official BBMP boundary (`configs/bbmp_boundary.geojson`) 717.21 km². |
| **M3** | Canonical schema transformation, H3 spatial indexing | **COMPLETE AND VERIFIED.** 246,856 source POIs transformed to canonical schema. |
| **M4** | Multi-strategy candidate generation & blocking | **COMPLETE AND VERIFIED.** 605,428 candidate pairs generated (99.99376% reduction ratio). |
| **M5–M8** | Benchmark framework, CLI annotation, pilot AI adoption | **COMPLETE AND VERIFIED.** 50 pilot pairs auto-adopted into benchmark. |
| **M9** | 44-dimensional pairwise feature engineering | **COMPLETE AND VERIFIED.** `pairwise_features.parquet` (605,428 rows x 44 features). |
| **M10–M13** | Conflation graph, rule baseline, bipartite matching | **COMPLETE AND VERIFIED.** Bipartite graph resolution, star dominance margin. |
| **M14** | Leakage-safe component blocking & QC sampling | **COMPLETE AND VERIFIED.** Disjoint connected component splitting. |
| **M15–M16** | Supervised LightGBM matcher & graph conflation | **COMPLETE AND VERIFIED.** Model serialized with 44 features; 8,773 resolved equivalence entities. |
| **M17–M17.1**| Production pipeline, incremental engine, safeguards | **COMPLETE AND VERIFIED.** Incremental delta propagation; 0 ATM-to-bank cross merges; 94 honorific safeguards. |
| **M18–M18.2**| Quality audit, reconciliation & expansion planning | **COMPLETE AND VERIFIED.** Reconciled benchmark pool to 550 pairs ($92 + 8 + 450$); authored expansion plan. |

---

## 3. Discovered Limitations, Open Defects, and Technical Debt

1. **Evaluation Sample Size Bottleneck:**
   - Pure human ground truth is limited to **51 unique pairs** (`view_gold_human.parquet`).
   - The held-out test partition contains only **18 binary labeled pairs** (12 MATCH, 6 NON_MATCH).
   - Only **13 test pairs are pure human-verified** (11 MATCH, 2 NON_MATCH), with **5 AI-adopted pairs**.
   - Wilson 95% confidence intervals are wide ($[0.7575, 1.0000]$ for Precision/Recall, $[0.3424, 1.0000]$ for human negative specificity).
2. **Absence of Native Kannada Characters in Evaluation:**
   - The 18 test pairs have **0 Kannada script instances**.
   - The 550-pair operational pool contains **0 native Kannada unicode characters** ($\text{U+0C80}$ to $\text{U+0CFF}$).
   - However, raw OSM contains **6,212 POIs** with `name_kn` tags and Overture contains **400 POIs** with Kannada in `name_primary`. A dedicated candidate generation tool is required to extract native Indic evaluation candidates.
3. **Absence of End-to-End Graph Evaluation Benchmark:**
   - Evaluation metrics in M18/M18.1 measured pairwise LightGBM classification on 18 pairs.
   - There is no independent graph-level evaluation framework measuring whether the bipartite graph resolver accurately preserves clusters or causes over-merging / under-merging on real-world multi-node subgraphs.
4. **Physical Disk vs. M17.1 Analytical Re-evaluation Separation:**
   - `conflation_edges.parquet` on disk contains the M16.1 baseline (10,659 accepted equivalence edges), while M17.1 established that active honorific safeguards reclassify 73 edges into REVIEW (yielding 10,586 accepted equivalence edges).
   - `canonical_pois.parquet` physically reflects the M16.1 baseline (8,773 cross-source entities).

---

## 4. Prioritized Master Execution Roadmap

To take the project from its current state to a genuinely complete, reproducible, and deliverable state, execution will proceed through the following phases:

1. **Phase One: Requirements & Subsystem Completion Audit**
   - Conduct structured inspection of all 7 core subsystems (Acquisition, Normalization, Candidate Generation, Features, Matching, Graph Resolution, Incremental, Validation).
   - Classify each subsystem with exact evidence.
2. **Phase Two: Native Kannada Candidate Extraction & Benchmark Tooling**
   - Implement deterministic Kannada candidate extraction (`scripts/extract_kannada_benchmark_candidates.py`) querying raw OSM (`name_kn`) and Overture places within 100m.
   - Generate stratified candidate queue (`data/processed/benchmark/indic/kannada_evaluation_candidates.csv`, 150 candidate pairs).
   - Create reproducible double-blind human annotation CLI utility.
3. **Phase Three: Leakage-Safe Partitioning & Cryptographic Manifests**
   - Validate component-blocked partitioning across candidate sets.
   - Generate SHA-256 cryptographic manifests for all evaluation artifacts.
4. **Phase Four: Model & Baseline Evaluation Suite**
   - Implement unified multi-baseline evaluation harness (`scripts/evaluate_all_baselines.py`) reporting Precision, Recall, F1, Specificity, Brier score, and Wilson 95% CIs across LightGBM, Rule-Based, Jaro-Winkler, and Distance baselines.
5. **Phase Five: End-to-End Graph Resolution Evaluation Framework**
   - Build dedicated graph evaluation harness (`scripts/evaluate_graph_resolution.py`) testing adversarial graph structures (1-to-many, many-to-1, competing star edges, container hierarchies).
   - Evaluate over-merging, under-merging, and component consistency.
6. **Phase Six & Seven: Domain Safeguards & Incremental Processing Audit**
   - Test ATM-branch vetoes, honorific prefix guards, and campus container hierarchies.
   - Validate incremental delta detection, idempotency, and component stability.
7. **Phase Eight & Ten: Full Test Suite & Resource Profiling**
   - Execute and document automated test suite.
   - Profile throughput and memory footprint on Apple Silicon M3 (8 GB RAM).
8. **Phase Nine & Twelve: Final Documentation Package & Operations Guide**
   - Update README, architecture guide, and operational instructions.
   - Author comprehensive final project completion report.
9. **Phase Eleven & Thirteen: Final Technical Audit, Claims Register & Release**
   - Compile final claims register with verified evidence.
   - Verify git status and finalize local delivery.
