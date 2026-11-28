#!/usr/bin/env python3
"""
Verify Partition Independence and Generate Cryptographic Benchmark Manifests.

This script performs complete, multi-dimensional leakage checks across all
benchmark and evaluation partitions:
1. Exact candidate pair disjointness
2. Reversed candidate pair disjointness
3. OpenStreetMap source entity disjointness
4. Overture Maps source entity disjointness
5. Bipartite connected graph component disjointness (pure standard library BFS)
6. Generates SHA-256 cryptographic hashes for locked evaluation manifests.
"""

import os
import sys
import json
import hashlib
from typing import Dict, Set, Any, List, Tuple
from collections import defaultdict, deque
import pyarrow.parquet as pq

# Bootstrapping sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def calculate_sha256(file_path: str) -> str:
    """Calculate the cryptographic SHA-256 digest of a file on disk."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def get_connected_components(adj: Dict[str, Set[str]]) -> List[Set[str]]:
    """Compute connected components using breadth-first search."""
    visited = set()
    components = []
    for node in adj:
        if node not in visited:
            comp = set()
            queue = deque([node])
            visited.add(node)
            while queue:
                curr = queue.popleft()
                comp.add(curr)
                for nbr in adj[curr]:
                    if nbr not in visited:
                        visited.add(nbr)
                        queue.append(nbr)
            components.append(comp)
    return components


def audit_leakage_and_manifests():
    partitions = {
        "train": "data/processed/supervised/train_features.parquet",
        "validation": "data/processed/supervised/validation_features.parquet",
        "test": "data/processed/supervised/test_features.parquet"
    }
    
    print("=" * 80)
    print("INDEPENDENT LEAKAGE & PARTITIONING INTEGRITY VERIFICATION")
    print("=" * 80)
    
    data = {}
    pair_sets: Dict[str, Set[Tuple[str, str]]] = {}
    rev_pair_sets: Dict[str, Set[Tuple[str, str]]] = {}
    osm_entity_sets: Dict[str, Set[str]] = {}
    ov_entity_sets: Dict[str, Set[str]] = {}
    
    # Adjacency maps for BFS component computation
    adj_by_split: Dict[str, Dict[str, Set[str]]] = {}
    unified_adj: Dict[str, Set[str]] = defaultdict(set)
    edge_split: Dict[Tuple[str, str], str] = {}
    
    for split, path in partitions.items():
        if not os.path.exists(path):
            raise FileNotFoundError(f"Partition file not found: {path}")
            
        t = pq.read_table(path)
        data[split] = t
        
        pairs = set()
        rev_pairs = set()
        osms = set()
        ovs = set()
        adj = defaultdict(set)
        
        osm_col = "osm_source_id" if "osm_source_id" in t.column_names else "osm_id"
        ov_col = "ov_source_id" if "ov_source_id" in t.column_names else "ov_id"
        
        for i in range(t.num_rows):
            u = t[osm_col][i].as_py()
            v = t[ov_col][i].as_py()
            pairs.add((u, v))
            rev_pairs.add((v, u))
            osms.add(u)
            ovs.add(v)
            adj[u].add(v)
            adj[v].add(u)
            unified_adj[u].add(v)
            unified_adj[v].add(u)
            edge_split[(u, v)] = split
            edge_split[(v, u)] = split
            
        pair_sets[split] = pairs
        rev_pair_sets[split] = rev_pairs
        osm_entity_sets[split] = osms
        ov_entity_sets[split] = ovs
        adj_by_split[split] = adj
        
        comp_count = len(get_connected_components(adj))
        print(f"Partition [{split.upper()}]: {t.num_rows} rows | {len(pairs)} pairs | "
              f"{len(osms)} OSM entities | {len(ovs)} Overture entities | {comp_count} components")

    # 1. Pair Disjointness
    print("\n--- 1. Pair-Level Disjointness Checks ---")
    tr_val_p = pair_sets["train"] & pair_sets["validation"]
    tr_te_p = pair_sets["train"] & pair_sets["test"]
    val_te_p = pair_sets["validation"] & pair_sets["test"]
    print(f"Train ∩ Validation pairs: {len(tr_val_p)}")
    print(f"Train ∩ Test pairs:       {len(tr_te_p)}")
    print(f"Validation ∩ Test pairs:  {len(val_te_p)}")
    assert len(tr_val_p) == 0 and len(tr_te_p) == 0 and len(val_te_p) == 0, "Pair leakage detected!"

    # 2. Reversed Pair Disjointness
    print("\n--- 2. Permuted / Reversed Pair Disjointness Checks ---")
    tr_val_rp = pair_sets["train"] & rev_pair_sets["validation"]
    tr_te_rp = pair_sets["train"] & rev_pair_sets["test"]
    val_te_rp = pair_sets["validation"] & rev_pair_sets["test"]
    print(f"Train ∩ Reversed(Validation): {len(tr_val_rp)}")
    print(f"Train ∩ Reversed(Test):       {len(tr_te_rp)}")
    print(f"Validation ∩ Reversed(Test):  {len(val_te_rp)}")
    assert len(tr_val_rp) == 0 and len(tr_te_rp) == 0 and len(val_te_rp) == 0, "Reversed pair leakage detected!"

    # 3. OSM Entity Disjointness
    print("\n--- 3. OSM Source Entity Disjointness Checks ---")
    tr_val_osm = osm_entity_sets["train"] & osm_entity_sets["validation"]
    tr_te_osm = osm_entity_sets["train"] & osm_entity_sets["test"]
    val_te_osm = osm_entity_sets["validation"] & osm_entity_sets["test"]
    print(f"Train ∩ Validation OSM IDs: {len(tr_val_osm)}")
    print(f"Train ∩ Test OSM IDs:       {len(tr_te_osm)}")
    print(f"Validation ∩ Test OSM IDs:  {len(val_te_osm)}")
    assert len(tr_val_osm) == 0 and len(tr_te_osm) == 0 and len(val_te_osm) == 0, "OSM entity leakage detected!"

    # 4. Overture Entity Disjointness
    print("\n--- 4. Overture Source Entity Disjointness Checks ---")
    tr_val_ov = ov_entity_sets["train"] & ov_entity_sets["validation"]
    tr_te_ov = ov_entity_sets["train"] & ov_entity_sets["test"]
    val_te_ov = ov_entity_sets["validation"] & ov_entity_sets["test"]
    print(f"Train ∩ Validation Overture IDs: {len(tr_val_ov)}")
    print(f"Train ∩ Test Overture IDs:       {len(tr_te_ov)}")
    print(f"Validation ∩ Test Overture IDs:  {len(val_te_ov)}")
    assert len(tr_val_ov) == 0 and len(tr_te_ov) == 0 and len(val_te_ov) == 0, "Overture entity leakage detected!"

    # 5. Connected Component Disjointness
    print("\n--- 5. Bipartite Connected Component Disjointness Checks ---")
    all_components = get_connected_components(unified_adj)
    split_cross_components = 0
    for comp in all_components:
        comp_splits = set()
        for node in comp:
            for nbr in unified_adj[node]:
                comp_splits.add(edge_split[(node, nbr)])
        if len(comp_splits) > 1:
            split_cross_components += 1
            
    print(f"Total Bipartite Connected Components: {len(all_components)}")
    print(f"Components crossing partition boundaries: {split_cross_components}")
    assert split_cross_components == 0, "Connected component leakage detected across partitions!"
    
    print("\n>>> ALL LEAKAGE AUDIT CHECKS PASSED: ZERO LEAKAGE CONFIRMED.")
    
    # 6. Cryptographic Manifest Generation
    print("\n--- 6. Cryptographic Artifact Hashes (SHA-256) ---")
    manifest = {
        "benchmark_suite_id": "bbmp_conflation_benchmark_v1_locked",
        "verification_timestamp": "2026-11-28T05:00:00Z",
        "leakage_audit_result": "ZERO_LEAKAGE_CONFIRMED",
        "partitions": {}
    }
    
    for split, path in partitions.items():
        h = calculate_sha256(path)
        manifest["partitions"][split] = {
            "path": path,
            "sha256": h,
            "total_rows": data[split].num_rows,
            "binary_labeled_rows": sum(1 for b in data[split]["is_binary_target"].to_pylist() if str(b).lower() == "true")
        }
        print(f"[{split.upper()}] SHA-256: {h} ({path})")
        
    out_manifest_path = "data/processed/supervised/locked_partition_manifest.json"
    with open(out_manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"\nManifest successfully written to: {out_manifest_path}")


if __name__ == "__main__":
    audit_leakage_and_manifests()
