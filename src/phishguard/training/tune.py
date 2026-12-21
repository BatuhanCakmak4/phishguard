"""Choose module weights and category thresholds on the validation set."""

from __future__ import annotations

from itertools import product

import numpy as np
import pandas as pd

from ..scoring.hybrid import MODULES, ScoringConfig

PHISHING_MAX_FPR = 0.01
SUSPICIOUS_MAX_FPR = 0.05
CONTENT_WEIGHTS = (0.6, 0.7, 0.8, 0.9, 1.0)
RECALL_TOLERANCE = 0.01
RULE_WEIGHTS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)


def hybrid_scores(scores: pd.DataFrame, weights: dict[str, float]) -> np.ndarray:
    """Vectorised twin of ScoringConfig.combine. NaN marks an unavailable module."""
    values = scores[list(MODULES)].to_numpy(dtype=float)
    parts = np.nan_to_num(values) * np.array([weights[m] for m in MODULES]) / 100.0
    return 100.0 * (1.0 - np.prod(1.0 - parts, axis=1))


def threshold_for_fpr(scores: np.ndarray, labels: np.ndarray, max_fpr: float) -> float:
    """Lowest threshold (0.5 steps) that keeps the false positive rate within the limit."""
    legitimate = scores[labels == 0]
    for threshold in np.arange(5.0, 100.0, 0.5):
        if np.mean(legitimate >= threshold) <= max_fpr:
            return float(threshold)
    return 99.5


def tune(scores: pd.DataFrame, labels: np.ndarray) -> tuple[ScoringConfig, pd.DataFrame]:
    """Grid search the weights: highest recall at a 1% false positive rate.

    Among combinations within one point of the best recall, the one that relies least on the
    URL and header rules wins. The legitimate corpora are old and rarely carry SPF, DKIM or
    DMARC results, so validation data underestimates the false alarms of those rules.

    The validation set is used twice, once with and once without header scores, because
    typed-in messages have no headers and share the same thresholds.
    """
    pooled = pd.concat([scores, scores.assign(header=np.nan)], ignore_index=True)
    pooled_labels = np.concatenate([labels, labels])
    rows = []
    for combination in product(CONTENT_WEIGHTS, RULE_WEIGHTS, RULE_WEIGHTS):
        weights = dict(zip(MODULES, combination, strict=True))
        combined = hybrid_scores(pooled, weights)
        phishing = threshold_for_fpr(combined, pooled_labels, PHISHING_MAX_FPR)
        rows.append(
            weights
            | {
                "phishing_threshold": phishing,
                "suspicious_threshold": threshold_for_fpr(combined, pooled_labels, SUSPICIOUS_MAX_FPR),
                "recall": float(np.mean(combined[pooled_labels == 1] >= phishing)),
            }
        )
    grid = pd.DataFrame(rows).sort_values("recall", ascending=False, ignore_index=True)
    close = grid[grid["recall"] >= grid["recall"].max() - RECALL_TOLERANCE]
    close = close.assign(rules=(close["url"] + close["header"]).round(2))
    best = close.sort_values(["rules", "content", "recall"], ascending=[True, False, False]).iloc[0]
    config = ScoringConfig(
        weights={m: float(best[m]) for m in MODULES},
        suspicious_threshold=float(best["suspicious_threshold"]),
        phishing_threshold=float(best["phishing_threshold"]),
    )
    return config, grid
