# India-Specific POI Conflation: Repository Navigation & Operations Guide

**Scope:** Canonical Engineering Guide for Developers, Operators, and Auditors
**Project:** India-Specific POI Conflation (OpenStreetMap & Overture Maps)
**Study Boundary:** Bruhat Bengaluru Mahanagara Palike (BBMP), Bengaluru, Karnataka, India
**Target Audience:** Software engineers, geospatial data engineers, ML engineers, and technical auditors

---

## 1. Executive Overview & System Purpose

The **India-Specific POI Conflation** platform is an end-to-end entity resolution and record-linkage system engineered to reconcile, deduplicate, and conflate Point of Interest (POI) records from two divergent open geospatial sources:
1. **OpenStreetMap (OSM):** Contributor-driven geospatial data rich in vernacular Kannada script, detailed local tags, and fine-grained spatial geometries (49,036 raw records in BBMP).
2. **Overture Maps Places:** Machine-extracted and aggregated commercial data with high coverage of corporate entities, predominantly English naming, and standardized categories (197,820 raw records in BBMP).

### Core Engineering Challenges Solved
- **Extreme Spatial Density:** Commercial complexes and bazaars (e.g., Chickpet, Commercial Street) house dozens of distinct businesses within 10–15 meters of each other, rendering conventional spatial-proximity heuristics insufficient.
- **Multilingual Script Divide:** 12.67% of OSM POIs in Bengaluru use native Kannada script, compared to only 0.20% of Overture records. The system utilizes ISO 15919 transliteration and phonetic normalization to bridge cross-script gaps.
- **Honorific Collisions:** Shared religious and civil honorifics (*Sri*, *Shree*, *St.*, *Dr.*) create artificially inflated string-similarity scores between entirely unrelated businesses (e.g., *Sri Raghavendra Stores* vs. *Sri Manjunatha Bakery*).
- **Collocated Functional Relationships:** Standalone ATMs operating inside bank branches, or retail shops operating within shopping malls, represent hierarchical parent-child or facility relationships rather than duplicate entities. Merging them corrupts geographic reality.

---

## 2. Repository Layout & Structural Map

The repository is organized into strictly bounded directories:

```text
India_Specific_POI_Conflation/
├── configs/                          # 5 production configuration YAMLs and BBMP GeoJSON boundary
│   ├── bbmp_boundary.geojson         # Formal municipal boundary polygon (19,964 lines)
│   ├── data_sources.yaml             # Source endpoints, URLs, and extraction parameters
│   ├── geography.yaml                # Spatial projection (EPSG:3857) and coordinate bounds
│   ├── matching_baseline.yaml        # Rule Baseline V1/V2 weights and veto rules
│   └── supervised_matching_config.yaml # LightGBM hyperparameters and feature definitions
├── data/                             # 54 local datasets (gitignored, total 376.32 MB)
│   ├── raw/                          # Raw OSM (.osm.pbf, .parquet) and Overture (.parquet) extracts
│   └── processed/                    # Intermediates, candidate pairs, features, and outputs
│       ├── benchmark/                # CRITICAL: 34 non-regenerable ground-truth & annotation files
│       ├── candidate_pairs/          # 605,428 blocked candidate pairs
│       ├── canonical/                # Final conflated POI store, graph edges, and relationships
│       ├── features/                 # 44-dimensional pairwise feature matrix (70.4 MB)
│       ├── predictions/              # Supervised LightGBM prediction universe (11.4 MB)
│       └── review/                   # Prioritized ambiguous human review queues
├── docs/                             # 27 technical architecture specifications and guides
│   ├── repository_operations_guide.md # This guide: authoritative navigation & runbook
│   ├── system_architecture.md        # Detailed subsystem architecture specification
│   ├── canonical_entity_resolution.md # Rule-based M10 graph resolution mechanics
│   ├── graph_conflation_and_entity_resolution.md # Supervised M16 graph conflation specification
│   ├── supervised_matching_system.md # LightGBM and TreeSHAP explainability design
│   ├── human_annotation_protocol.md  # 3-tier annotation guidelines and edge cases
│   └── ...                           # Historical milestone deep-dives
├── models/                           # 4 serialized model binaries and metadata
│   ├── supervised_poi_matcher_v1.joblib # Production LightGBM classifier (T=0.58)
│   ├── supervised_poi_matcher_v1_metadata.json # Training hyperparameters and feature importances
│   ├── supervised_rf_poi_matcher_v1.joblib # Random Forest fallback classifier
│   └── supervised_rf_poi_matcher_v1.json   # Random Forest training run metadata
├── reports/                          # 89 milestone reports, audit summaries, and 10 PNG figures
│   ├── FINAL_PROJECT_AUDIT.md        # Comprehensive technical audit of M0–M18
│   ├── REPOSITORY_STRUCTURE_AND_FILE_PURPOSE_AUDIT.md # File-by-file purpose catalogue
│   ├── REPOSITORY_CLEANUP_AND_REORGANIZATION_PLAN.md # Structural cleanup verification plan
│   └── figures/                      # 10 publication-quality distribution plots (PNG)
├── scripts/                          # 48 standalone CLI entry points, runners, and diagnostic tools
├── src/poi_conflation/               # Core production library (78 modules across 14 packages)
├── src/__init__.py                   # Root package initializer
├── tests/                            # 26 automated pytest suites (235 tests, 100% passing)
├── .gitignore                        # Git exclusion rules (safeguarding data, models, bytecode)
├── PROJECT_STATE.md                  # Comprehensive milestone delivery ledger and changelog
├── pyproject.toml                    # Build system and dependency specification (PEP 517/621)
└── README.md                         # Public repository showcase and quickstart
```

---

## 3. Architecture & 14 Domain Package Responsibilities

The core library under `src/poi_conflation/` is structured into 14 domain packages following strict separation of concerns:

| Package | Modules | Primary Responsibility | Central Modules |
|---|---:|---|---|
| **`ingestion`** | 4 | Source acquisition, PBF/Parquet extraction, and BBMP spatial polygon filtering | `osm.py`, `overture.py`, `boundary.py` |
| **`transformation`** | 2 | Schema attribute mapping, coordinate transformation, and standard canonical schema conversion | `canonical_transformer.py` |
| **`indexing`** | 2 | Uber H3 discrete global grid partitioning across resolutions 7, 8, and 9 | `h3_indexer.py` |
| **`blocking`** | 6 | Multi-strategy candidate generation (H3 res 8/9, lexical n-grams, Kannada phonetic) | `candidate_engine.py`, `spatial.py`, `multilingual.py` |
| **`features`** | 8 | 44-dimensional pairwise feature extraction spanning spatial, lexical, category, and Indic dimensions | `extractor.py`, `schema.py`, `translit_features.py` |
| **`matching`** | 11 | Pairwise scoring engines (Rule V1/V2, LightGBM, Random Forest, TreeSHAP, Review Prioritizer) | `supervised_model.py`, `engine_v2.py`, `batch_inference.py` |
| **`graph`** | 8 | Bipartite conflation graph, connected components, star dominance resolution ($T=0.58$), safeguards | `bipartite_graph.py`, `supervised_resolver.py`, `safeguards.py` |
| **`models`** | 3 | Core Pydantic domain models for POIs, candidate pairs, entities, and category taxonomy | `canonical.py`, `categories.py` |
| **`delta`** | 3 | Source snapshot management, SHA-256 fingerprinting, and differential change detection | `detector.py`, `snapshot.py` |
| **`lineage`** | 2 | Cryptographic entity lineage ledger, merge/split tracking, and provenance persistence | `ledger.py` |
| **`pipeline`** | 4 | Multi-stage production orchestration, atomic directory swapping, rollback, and CLI interface | `orchestrator.py`, `config.py`, `__main__.py` |
| **`validation`** | 3 | Continuous geospatial integrity gate, topological boundary checks, and inventory reconciliation | `conflation_validator.py`, `validators.py` |
| **`benchmark`** | 14 | Ground-truth lifecycle, stratified sampling, annotation schemas, IAA metrics, and provenance | `workflow.py`, `adjudication.py`, `provenance.py` |
| **`analysis`** | 7 | Post-conflation geospatial intelligence, distance density profiling, and Indic language analysis | `geospatial_intelligence.py`, `indic_language_intelligence.py` |

---

## 4. End-to-End Conflation Data Flow

The complete conflation execution path consists of six sequential stages:

```mermaid
flowchart TD
    subgraph STAGE1 [1. Ingestion & Spatial Indexing]
        OSM_RAW["OSM PBF Extract\n(49,036 POIs)"] --> ING_OSM["ingestion.osm"]
        OV_RAW["Overture GeoParquet\n(197,820 Places)"] --> ING_OV["ingestion.overture"]
        BND["configs/bbmp_boundary.geojson"] --> ING_BND["ingestion.boundary"]
        ING_OSM --> TRN["transformation.canonical_transformer"]
        ING_OV --> TRN
        ING_BND --> TRN
        TRN --> CAN_POIS["data/processed/canonical_pois.parquet\n(246,856 source POIs)"]
        CAN_POIS --> H3["indexing.h3_indexer"]
        H3 --> CAN_H3["data/processed/canonical_pois_h3.parquet"]
    end

    subgraph STAGE2 [2. Candidate Blocking]
        CAN_H3 --> BLK["blocking.candidate_engine\n- Spatial (H3 r8/r9, <=50m)\n- Exact Name Match\n- Token Containment (<=100m)\n- Kannada Transliteration"]
        BLK --> PAIRS["data/processed/candidate_pairs/\ncandidate_pairs_union.parquet\n(605,428 Candidate Edges)"]
    end

    subgraph STAGE3 [3. Feature Extraction]
        PAIRS --> FEAT["features.extractor\n- 44-D Pairwise Features\n- Projected Metric Distance\n- Indic/Kannada Token Overlap\n- Taxonomic Category Compatibility"]
        FEAT --> FEAT_PQ["data/processed/features/\npairwise_features.parquet\n(605,428 rows x 47 cols)"]
    end

    subgraph STAGE4 [4. Supervised Inference & Safeguards]
        FEAT_PQ --> LGBM["models/supervised_poi_matcher_v1.joblib\n(LightGBM Classifier, T=0.58)"]
        LGBM --> PREDS["data/processed/predictions/\nsupervised_predictions_universe.parquet"]
        PREDS --> SAFE["graph.safeguards\n- ATM vs Bank Branch Veto\n- Shared Honorific Disambiguation\n- Collocated Retail Container Veto"]
    end

    subgraph STAGE5 [5. Bipartite Graph Conflation]
        SAFE --> GRAPH["graph.bipartite_graph\n(Connected Components)"]
        GRAPH --> STAR["graph.supervised_resolver\n(Star Dominance Heuristic\nMargin Delta >= 0.15)"]
        STAR --> CAN_OUT["data/processed/canonical/\n- canonical_pois.parquet (238,083 entities)\n- conflation_edges.parquet (605,428 edges)\n- poi_relationships.parquet (985 relationships)\n- unresolved_pairs.parquet (2,842 review pairs)"]
    end

    subgraph STAGE6 [6. Continuous Validation & Lineage]
        CAN_OUT --> VAL["validation.conflation_validator\n- 100% Source Accounting\n- BBMP Boundary Enclosure\n- Coordinate Validity Range"]
        CAN_OUT --> LIN["lineage.ledger\n(Cryptographic Hash Provenance)"]
        VAL --> REP["reports/m17_validation_report.json\nStatus: PASSED"]
    end
```

---

## 5. Authoritative Operational Scripts Reference (48 Scripts)

The 48 standalone scripts in `scripts/` are classified below by operational domain.

### 5.1 Primary Production Pipeline Entry Points
Run these commands to execute or orchestrate the production pipeline:

| Script Name | Purpose | Key Inputs | Key Outputs |
|---|---|---|---|
| `python -m src.poi_conflation.pipeline` | Master multi-stage pipeline CLI (`run`, `delta`, `validate`) | Raw data, models | `data/processed/canonical/` |
| `scripts/run_graph_conflation_pipeline.py` | Full supervised graph conflation & canonical export | Features, predictions | Canonical parquet tables & GeoJSON |
| `scripts/run_ingestion_pipeline.py` | Ingests and normalizes raw OSM and Overture data | Raw PBF, GeoParquet | `data/processed/canonical_pois.parquet` |
| `scripts/run_candidate_generation.py` | Runs multi-strategy spatial/lexical candidate blocking | Canonical POIs with H3 | `candidate_pairs_union.parquet` |
| `scripts/extract_pairwise_features.py` | Extracts 44 pairwise features across candidate pairs | Candidate pairs | `pairwise_features.parquet` |
| `scripts/run_batch_inference.py` | Generates LightGBM prediction probabilities | Features, model | `supervised_predictions_universe.parquet` |
| `scripts/train_supervised_matcher.py` | Trains LightGBM and Random Forest classifiers | Training features | `models/*.joblib`, `models/*.json` |
| `scripts/prioritize_review_queue.py` | Prioritizes unresolved pairs into explainable bands | Unresolved pairs | `reports/m18_review_queue_analysis.md` |

### 5.2 Data Acquisition & Preprocessing
Execute when bootstrapping a new environment or updating source data:

| Script Name | Purpose | Execution Command |
|---|---|---|
| `scripts/acquire_boundary.py` | Downloads and verifies official BBMP boundary polygon | `python scripts/acquire_boundary.py` |
| `scripts/acquire_osm.py` | Downloads and extracts Bengaluru OSM POIs from Geofabrik | `python scripts/acquire_osm.py` |
| `scripts/acquire_overture.py` | Queries and streams Overture Places via DuckDB | `python scripts/acquire_overture.py` |
| `scripts/transform_canonical.py` | Transforms raw extracts into standardized schema | `python scripts/transform_canonical.py` |
| `scripts/run_h3_indexing.py` | Generates H3 indices at resolutions 7, 8, and 9 | `python scripts/run_h3_indexing.py` |

### 5.3 Benchmark & Ground Truth Annotation Lifecycle
Used to manage training partitions, active learning, and human review:

| Script Name | Purpose | Execution Command |
|---|---|---|
| `scripts/annotate.py` | Terminal-based interactive tool for human annotators | `python scripts/annotate.py --user reviewer_1` |
| `scripts/consolidate_operational_benchmark.py` | Consolidates human and AI labels into training sets | `python scripts/consolidate_operational_benchmark.py` |
| `scripts/build_supervised_training_dataset.py` | Joins annotations with features for model training | `python scripts/build_supervised_training_dataset.py` |
| `scripts/partition_dataset.py` | Creates spatially isolated train/val/test splits | `python scripts/partition_dataset.py` |
| `scripts/generate_ai_suggestions.py` | Generates structured AI suggestions for review queue | `python scripts/generate_ai_suggestions.py` |
| `scripts/generate_iaa_final_report.py` | Computes Cohen's Kappa inter-annotator agreement | `python scripts/generate_iaa_final_report.py` |
| `scripts/run_human_adjudication_benchmark.py` | Resolves conflicting multi-annotator reviews | `python scripts/run_human_adjudication_benchmark.py` |
| `scripts/prepare_human_review_queue.py` | Prepares review queues from ambiguous clusters | `python scripts/prepare_human_review_queue.py` |

### 5.4 Evaluation, Audit & Diagnostics
Used for model benchmarking, discrepancy analysis, and publication figures:

| Script Name | Purpose | Execution Command |
|---|---|---|
| `scripts/evaluate_conflation_quality.py` | Master quality evaluation across all benchmark views | `python scripts/evaluate_conflation_quality.py` |
| `scripts/evaluate_matching_baseline.py` | Evaluates rule baseline against human-verified CSV | `python scripts/evaluate_matching_baseline.py` |
| `scripts/evaluate_supervised_matcher.py` | Evaluates LightGBM and RF models on test partition | `python scripts/evaluate_supervised_matcher.py` |
| `scripts/run_geospatial_intelligence.py` | Computes distance distributions and saves PNG figures | `python scripts/run_geospatial_intelligence.py` |
| `scripts/run_indic_language_analysis.py` | Analyzes Kannada transliteration and bilingual coverage | `python scripts/run_indic_language_analysis.py` |
| `scripts/run_m18_error_analysis.py` | Profiles false-positive and false-negative archetypes | `python scripts/run_m18_error_analysis.py` |
| `scripts/run_supervised_error_analysis.py` | Generates TreeSHAP feature attribution plots | `python scripts/run_supervised_error_analysis.py` |
| `scripts/audit_dataset_integrity.py` | Audits coordinate nullity and geometry validity | `python scripts/audit_dataset_integrity.py` |
| `scripts/reconcile_benchmark_provenance.py` | Verifies accounting of human-verified pairs | `python scripts/reconcile_benchmark_provenance.py` |

---

## 6. Data Classification & Benchmark Preservation Rules

To guarantee scientific auditability and prevent irrecoverable data loss, repository data is strictly stratified into regenerable assets versus permanent ground-truth evidence.

```text
data/
├── raw/                              # REGENERABLE (Downloadable via S3 / Geofabrik)
│   ├── osm/                          # bengaluru_bbmp.osm.pbf, bengaluru_osm_pois.parquet
│   └── overture/                     # bengaluru_overture_places.parquet
├── processed/
│   ├── canonical_pois*.parquet       # REGENERABLE (Derived via transform_canonical.py)
│   ├── candidate_pairs/              # REGENERABLE (Derived via run_candidate_generation.py)
│   ├── features/                     # REGENERABLE (Derived via extract_pairwise_features.py)
│   ├── predictions/                  # REGENERABLE (Derived via run_batch_inference.py)
│   ├── canonical/                    # REGENERABLE (Derived via run_graph_conflation_pipeline.py)
│   ├── review/                       # REGENERABLE (Derived via prioritize_review_queue.py)
│   └── benchmark/                    # NON-REGENERABLE: PERMANENT GOLD GROUND TRUTH
│       ├── human_verified/           # benchmark_human_verified_v1.csv (CRITICAL: NEVER DELETE)
│       ├── annotations/              # annotations_human_reviewer_*.csv (CRITICAL)
│       ├── adjudicated/              # adjudication_records.jsonl (CRITICAL)
│       ├── partitions/               # train, validation, and test split partitions (CRITICAL)
│       └── operational/              # operational_benchmark_consolidated.parquet
```

### Immutable Ground-Truth Rule
> [!CAUTION]
> **Files under `data/processed/benchmark/` represent hundreds of hours of manual human annotation, second-review quality control, and formal adjudication.**
> These files CANNOT be procedurally recomputed. They must NEVER be deleted, overwritten, or moved. Doing so breaks evaluation reproducibility and invalidates model benchmarks.

---

## 7. Hermetic Environment Setup & Execution Instructions

### 7.1 Prerequisites
- Operating System: macOS (Apple Silicon / Intel) or Linux (Ubuntu 22.04+).
- Python Version: **Python 3.12** (managed via `pyenv` or native package manager).
- Hardware Constraint: The codebase is optimized to run comfortably on machines with **8 GB of RAM** by utilizing streaming chunked iterators in DuckDB and PyArrow. Avoid running multiple concurrent batch scripts.

### 7.2 Installation Procedure

1. **Clone the repository:**
   ```bash
   git clone https://github.com/sushantydv01/India_Specific_POI_Conflation.git
   cd India_Specific_POI_Conflation
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies from `pyproject.toml`:**
   ```bash
   pip install --upgrade pip
   pip install -e .
   ```
   *(Note: Dependencies are declared canonically in `pyproject.toml`. A separate `requirements-lock.txt` is not required).*

4. **Verify installation and CLI availability:**
   ```bash
   python -m src.poi_conflation.pipeline --help
   ```

---

## 8. Testing & Continuous Validation Protocol

The repository includes a comprehensive, deterministic automated test suite.

### 8.1 Running Automated Tests
Execute Pytest across the entire test suite:
```bash
pytest tests/
```
**Expected Verified Result:**
```text
====================== 235 passed, 14 warnings in ~20s =======================
```
*(Note: The 14 warnings originate from upstream third-party `matplotlib` font-config and `pyparsing` deprecation notices; zero warnings originate from `src/poi_conflation` code).*

### 8.2 Production Continuous Validation
To validate production canonical outputs against all domain integrity rules (coordinate range, BBMP boundary enclosure, 100% source record accounting, and schema validity):
```bash
python -m src.poi_conflation.pipeline validate
```
**Expected Output:**
```text
ValidationStatus.PASSED: 0 critical errors, 0 warnings
Canonical entity count: 238,083
Source POIs accounted for: 246,856 / 246,856 (100.0%)
```

---

## 9. Known System Limitations & Boundary Conditions

1. **Ground-Truth Volume Constraints:** The gold-standard test partition contains 18 high-confidence human-reviewed pairs, while the consolidated operational benchmark contains 588 pairs. Borderline matches in low-density rural fringes require continued human review queue expansion.
2. **Kannada Script Asymmetry:** Because Overture contains vernacular Kannada script for only 0.20% of Bengaluru POIs, cross-script recall depends entirely on ISO 15919 transliteration and Soundex phonetic blocking rules during candidate generation.
3. **Multi-Story Vertical Commercial Stacks:** In high-density shopping malls (e.g., Phoenix Marketcity, Orion Mall), dozens of retail stores share identical latitude and longitude coordinates. Without explicit 3D building floor level tags (`level=*`), the system conservatively routes collocated same-category pairs to the human review queue rather than forcing false merges.
4. **Hardcoded Test Paths:** 13 test files assert the presence of audited output files rooted in `reports/*.json`. These report files must remain in their established locations to maintain automated test pass guarantees.
