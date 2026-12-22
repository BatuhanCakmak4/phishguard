"""Choose module weights and category thresholds on the validation set."""

from __future__ import annotations

from itertools import product

import numpy as np
import pandas as pd

from ..data.split import source_kind
from ..scoring.hybrid import MODULES, ScoringConfig

# Highest accepted false positive rate per kind of legitimate mail. There are only a few dozen
# notices in the validation set, so a stricter limit for them would hang on a single message.
PHISHING_MAX_FPR = {"corpus": 0.01, "notice": 0.05}
SUSPICIOUS_MAX_FPR = {"corpus": 0.05, "notice": 0.10}
# Text alone may not decide everything, and a bad link must always count: most legitimate examples
# carry no real links, so validation data undervalues the URL rules.
CONTENT_WEIGHTS = (0.6, 0.7, 0.8)
URL_WEIGHTS = (0.5, 0.6, 0.7, 0.8)
HEADER_WEIGHTS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
RECALL_TOLERANCE = 0.01


def hybrid_scores(scores: pd.DataFrame, weights: dict[str, float]) -> np.ndarray:
    """Vectorised twin of ScoringConfig.combine. NaN marks an unavailable module."""
    values = scores[list(MODULES)].to_numpy(dtype=float)
    parts = np.nan_to_num(values) * np.array([weights[m] for m in MODULES]) / 100.0
    return 100.0 * (1.0 - np.prod(1.0 - parts, axis=1))


def guarded_threshold(
    values: np.ndarray, labels: np.ndarray, groups: np.ndarray, limits: dict[str, float]
) -> float:
    """Highest score that legitimate mail may reach; anything above it counts as an alarm.

    ``groups`` holds "language/kind" for each message, and every group must stay within its own
    limit. One limit for everything would let thousands of old personal e-mails hide a model
    that flags every shipping notice.
    """
    legitimate = labels == 0
    return max(
        float(np.quantile(values[legitimate & (groups == g)], 1 - limits[g.split("/")[1]], method="higher"))
        for g in np.unique(groups[legitimate])
    )


def group_names(frame: pd.DataFrame) -> np.ndarray:
    return (frame["language"] + "/" + frame["source"].map(source_kind)).to_numpy(dtype=str)


def _next_half_point(score: float) -> float:
    return float(min(99.5, np.floor(score * 2) / 2 + 0.5))


def tune(scores: pd.DataFrame, labels: np.ndarray, groups: np.ndarray) -> tuple[ScoringConfig, pd.DataFrame]:
    """Grid search the weights: highest recall within the false positive limits.

    Recall is averaged over the languages. Among combinations within one point of the best
    recall, the one that relies least on the URL and header rules wins. The legitimate corpora
    are old and rarely carry SPF, DKIM or DMARC results, so validation data underestimates the
    false alarms of those rules.

    The validation set is used twice, once with and once without header scores, because
    typed-in messages have no headers and share the same thresholds.
    """
    pooled = pd.concat([scores, scores.assign(header=np.nan)], ignore_index=True)
    pooled_labels = np.concatenate([labels, labels])
    pooled_groups = np.concatenate([groups, groups])
    languages = np.array([g.split("/")[0] for g in pooled_groups])
    phishing_sets = [(languages == x) & (pooled_labels == 1) for x in np.unique(languages)]
    rows = []
    for combination in product(CONTENT_WEIGHTS, URL_WEIGHTS, HEADER_WEIGHTS):
        weights = dict(zip(MODULES, combination, strict=True))
        combined = hybrid_scores(pooled, weights)
        limits = [
            _next_half_point(guarded_threshold(combined, pooled_labels, pooled_groups, rates))
            for rates in (SUSPICIOUS_MAX_FPR, PHISHING_MAX_FPR)
        ]
        rows.append(
            weights
            | {
                "suspicious_threshold": limits[0],
                "phishing_threshold": limits[1],
                "recall": float(
                    np.mean([np.mean(combined[m] >= limits[1]) for m in phishing_sets if m.any()])
                ),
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
