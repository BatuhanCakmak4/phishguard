"""Classification metrics."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support


def evaluate(labels: np.ndarray, predicted: np.ndarray, name: str) -> dict:
    """All rates treat phishing (1) as the positive class. Undefined rates are None."""
    tn, fp, fn, tp = (int(v) for v in confusion_matrix(labels, predicted, labels=[0, 1]).ravel())
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predicted, average="binary", pos_label=1, zero_division=0
    )
    return {
        "name": name,
        "n": len(labels),
        "n_phishing": tp + fn,
        "n_legitimate": tn + fp,
        "accuracy": round(float(accuracy_score(labels, predicted)), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "fpr": round(fp / (fp + tn), 4) if fp + tn else None,
        "fnr": round(fn / (fn + tp), 4) if fn + tp else None,
        "confusion": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }
