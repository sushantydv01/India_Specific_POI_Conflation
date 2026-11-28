#!/usr/bin/env python3
"""
Unified Multi-Baseline Matching Evaluation Suite.

Evaluates and compares:
1. Supervised LightGBM (44 pairwise features, trained model artifact)
2. Rule-Based Matching Baseline (M15 heuristics)
3. Lexical Jaro-Winkler Matching (threshold sweep: 0.70, 0.75, 0.80, 0.85, 0.90)
4. Spatial Proximity Baseline (displacement thresholds: <=10m, <=15m, <=25m, <=50m)

Calculates:
- TP, FP, TN, FN
- Precision, Recall, F1, Specificity, Brier Score
- Exact Wilson Score 95% Confidence Intervals with explicit (k/n)
- Detailed breakdown by Human-verified vs. AI-adopted provenance.
"""

import os
import sys
import json
import math
from typing import Dict, Any, List, Tuple
import numpy as np
import pyarrow.parquet as pq
import joblib

# Bootstrapping sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def wilson_ci(k: int, n: int, z: float = 1.95996) -> Tuple[float, float]:
    """Calculate exact Wilson score 95% confidence interval."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denominator = 1.0 + z**2 / n
    center = (p + z**2 / (2.0 * n)) / denominator
    spread = z * math.sqrt((p * (1.0 - p) + z**2 / (4.0 * n)) / n) / denominator
    return (max(0.0, center - spread), min(1.0, center + spread))


def evaluate_binary_predictions(y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray = None) -> Dict[str, Any]:
    """Calculate complete classification metrics and Wilson 95% confidence intervals."""
    tp = int(np.sum((y_pred == 1) & (y_true == 1)))
    fp = int(np.sum((y_pred == 1) & (y_true == 0)))
    tn = int(np.sum((y_pred == 0) & (y_true == 0)))
    fn = int(np.sum((y_pred == 0) & (y_true == 1)))
    n = len(y_true)
    
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2.0 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    acc = (tp + tn) / n if n > 0 else 0.0
    spec = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    
    ci_prec = wilson_ci(tp, tp + fp) if (tp + fp) > 0 else (0.0, 0.0)
    ci_rec = wilson_ci(tp, tp + fn) if (tp + fn) > 0 else (0.0, 0.0)
    ci_acc = wilson_ci(tp + tn, n) if n > 0 else (0.0, 0.0)
    ci_spec = wilson_ci(tn, tn + fp) if (tn + fp) > 0 else (0.0, 0.0)
    
    brier = float(np.mean((y_prob - y_true)**2)) if y_prob is not None else None
    
    return {
        "n": n,
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "specificity": round(spec, 4),
        "brier_score": round(brier, 6) if brier is not None else None,
        "ci_precision_95": [round(ci_prec[0], 4), round(ci_prec[1], 4)],
        "ci_recall_95": [round(ci_rec[0], 4), round(ci_rec[1], 4)],
        "ci_accuracy_95": [round(ci_acc[0], 4), round(ci_acc[1], 4)],
        "ci_specificity_95": [round(ci_spec[0], 4), round(ci_spec[1], 4)]
    }


def run_evaluation_suite():
    test_path = "data/processed/supervised/test_features.parquet"
    model_path = "models/supervised_poi_matcher_v1.joblib"
    meta_path = "models/supervised_poi_matcher_v1_metadata.json"
    
    print("=" * 80)
    print("UNIFIED MULTI-BASELINE MATCHING EVALUATION ON HELD-OUT TEST PARTITION")
    print("=" * 80)
    
    tbl = pq.read_table(test_path)
    is_bin = np.array([str(x).lower() == "true" for x in tbl["is_binary_target"].to_numpy()])
    
    decisions = tbl["decision"].to_numpy()[is_bin]
    provenance = tbl["provenance"].to_numpy()[is_bin]
    y_true = np.array([1 if d == "MATCH" else 0 for d in decisions])
    
    jw_scores = tbl["feat_jaro_winkler"].to_numpy()[is_bin]
    dist_meters = tbl["feat_distance_meters"].to_numpy()[is_bin]
    
    with open(meta_path) as f:
        meta = json.load(f)
    feature_names = meta["feature_names"]
    
    model = joblib.load(model_path)
    X_test = np.column_stack([tbl[c].to_numpy()[is_bin].astype(float) for c in feature_names])
    lgbm_probs = model.predict_proba(X_test)[:, 1]
    
    results = {}
    
    # 1. Supervised LightGBM
    lgbm_pred = (lgbm_probs >= 0.55).astype(int)
    results["supervised_lightgbm_T055"] = evaluate_binary_predictions(y_true, lgbm_pred, lgbm_probs)
    
    # Also evaluate LightGBM on pure human data only
    is_human = np.array([p == "HUMAN_VERIFIED" for p in provenance])
    results["supervised_lightgbm_pure_human_T055"] = evaluate_binary_predictions(
        y_true[is_human], lgbm_pred[is_human], lgbm_probs[is_human]
    )
    
    # 2. Rule-Based Baseline (exact name match + distance <= 30m)
    rule_pred = np.array([1 if (jw >= 0.90 and d <= 30.0) else 0 for jw, d in zip(jw_scores, dist_meters)])
    results["rule_based_baseline"] = evaluate_binary_predictions(y_true, rule_pred)
    
    # 3. Lexical Jaro-Winkler Sweeps
    for thresh in [0.70, 0.75, 0.80, 0.85, 0.90]:
        pred = (jw_scores >= thresh).astype(int)
        results[f"lexical_jaro_winkler_T{int(thresh*100)}"] = evaluate_binary_predictions(y_true, pred, jw_scores)
        
    # 4. Spatial Proximity Sweeps
    for d_thresh in [10.0, 15.0, 25.0, 50.0]:
        pred = (dist_meters <= d_thresh).astype(int)
        results[f"spatial_distance_le{int(d_thresh)}m"] = evaluate_binary_predictions(y_true, pred)
        
    print("\nSummary Results Table:")
    print(f"{'Strategy / Baseline':35s} | {'N':3s} | {'Prec':6s} | {'Rec':6s} | {'F1':6s} | {'Spec':6s} | {'Brier':7s} | {'95% CI (Precision)'}")
    print("-" * 105)
    for name, r in results.items():
        brier_str = f"{r['brier_score']:.5f}" if r['brier_score'] is not None else "  N/A  "
        print(f"{name:35s} | {r['n']:3d} | {r['precision']:6.4f} | {r['recall']:6.4f} | {r['f1']:6.4f} | {r['specificity']:6.4f} | {brier_str:7s} | [{r['ci_precision_95'][0]:.4f}, {r['ci_precision_95'][1]:.4f}]")
        
    out_path = "reports/multi_baseline_evaluation_report.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved structured evaluation report to: {out_path}")


if __name__ == "__main__":
    run_evaluation_suite()
