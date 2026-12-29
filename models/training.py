"""Optional, reproducible trainer for the Matbench experimental-gap benchmark.

Requires the optional training dependencies and an explicit user-triggered run:
    python -m models.training
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
from matbench.bench import MatbenchBenchmark
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.metrics import mean_absolute_error

from models.predictor import MODEL_PATH, META_PATH, composition_features

DATASET = "matbench_expt_gap"
SEED = 17


def main() -> None:
    benchmark = MatbenchBenchmark(autoload=False, subset=[DATASET])
    task = benchmark.tasks[0]
    task.load()
    all_features, all_targets = [], []
    heldout_true, heldout_pred = [], []
    for fold in range(5):
        train_inputs, train_targets = task.get_train_and_val_data(fold_number=fold)
        test_inputs, test_targets = task.get_test_data(fold_number=fold, include_target=True)
        X_train = np.asarray([composition_features(str(item)) for item in train_inputs])
        y_train = np.asarray([float(value) for value in train_targets])
        X_test = np.asarray([composition_features(str(item)) for item in test_inputs])
        y_test = np.asarray([float(value) for value in test_targets])
        fold_model = ExtraTreesRegressor(n_estimators=400, min_samples_leaf=2, random_state=SEED, n_jobs=-1)
        fold_model.fit(X_train, y_train)
        heldout_true.extend(y_test.tolist())
        heldout_pred.extend(fold_model.predict(X_test).tolist())
        if fold == 0:
            all_features = np.concatenate([X_train, X_test]).tolist()
            all_targets = np.concatenate([y_train, y_test]).tolist()
    mae = float(mean_absolute_error(heldout_true, heldout_pred))
    estimator = ExtraTreesRegressor(n_estimators=400, min_samples_leaf=2, random_state=SEED, n_jobs=-1)
    estimator.fit(np.asarray(all_features), np.asarray(all_targets))
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(estimator, MODEL_PATH, compress=3)
    digest = hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest()
    metadata = {
        "dataset": DATASET,
        "dataset_source": "https://matbench.materialsproject.org/",
        "target": "experimental band gap, eV",
        "feature_schema": "elemental-fractions-v1",
        "model": "ExtraTreesRegressor(n_estimators=400,min_samples_leaf=2,random_state=17)",
        "validation": "Concatenated Matbench five-fold test predictions; report is benchmark-protocol level and not an independent external test.",
        "cross_validation_mae_eV": mae,
        "n_total_rows": len(all_features),
        "n_heldout_predictions": len(heldout_true),
        "artifact_sha256": digest,
    }
    META_PATH.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Trained {DATASET}; held-out-fold MAE: {mae:.5f} eV; artifact SHA-256: {digest}")
    print("Review dataset terms and metadata before distributing the model artifact.")


if __name__ == "__main__":
    main()
