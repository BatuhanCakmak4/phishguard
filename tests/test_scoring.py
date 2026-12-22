import numpy as np
import pandas as pd
import pytest

from phishguard.parsing import parse_manual
from phishguard.scoring.hybrid import ScoringConfig
from phishguard.training.tune import guarded_threshold, hybrid_scores, tune


def test_combine_is_bounded_and_missing_equals_no_evidence():
    config = ScoringConfig()
    assert config.combine({"content": 100, "url": 100, "header": 100})[0] == pytest.approx(100)
    assert config.combine({"content": 70, "url": None, "header": None})[0] == pytest.approx(
        config.combine({"content": 70, "url": 0, "header": 0})[0]
    )
    assert config.combine({}) == (None, {})


def test_more_evidence_never_lowers_the_score():
    config = ScoringConfig()
    assert config.combine({"content": 60, "url": 50})[0] > config.combine({"content": 60, "url": 0})[0]


def test_training_and_inference_use_the_same_formula():
    config = ScoringConfig()
    table = pd.DataFrame({"content": [80, np.nan, 10], "url": [30, 60, np.nan], "header": [0, 20, np.nan]})
    expected = [
        config.combine({k: None if np.isnan(v) else v for k, v in row.items()})[0]
        for row in table.to_dict("records")
    ]
    np.testing.assert_allclose(hybrid_scores(table, config.weights), expected)


def test_categories():
    config = ScoringConfig(suspicious_threshold=40, phishing_threshold=60)
    assert [config.categorize(s) for s in (39.9, 40, 60)] == ["Legitimate", "Suspicious", "Phishing"]


def test_threshold_respects_the_false_positive_limit():
    scores, labels = np.arange(100.0), np.zeros(100, int)
    groups = np.array(["en/corpus"] * 100)
    assert np.mean(scores > guarded_threshold(scores, labels, groups, {"corpus": 0.05})) <= 0.05


def test_tune_orders_thresholds():
    rng = np.random.default_rng(0)
    labels = np.repeat([0, 1], 200)
    table = pd.DataFrame(
        {m: np.clip(rng.normal(20 + 50 * labels, 15), 0, 100) for m in ("content", "url", "header")}
    )
    config, _ = tune(table, labels, np.array(["en/corpus"] * 400))
    assert config.suspicious_threshold <= config.phishing_threshold


def test_detector_explains_phishing(detector):
    result = detector.analyze(
        parse_manual(
            "Urgent action required",
            "Your account has been suspended. Verify your account: http://paypa1.com/login",
            "PayPal <a@evil.net>",
            "b@gmail.com",
        )
    )
    assert result["category"] == "Phishing"
    assert {"phishing_language", "brand_lookalike", "reply_to_mismatch", "cue_threat"} <= {
        r["code"] for r in result["reasons"]
    }
    assert "olasılık değildir" in result["disclaimer"]


def test_unreadable_text_is_never_called_legitimate(detector):
    result = detector.analyze(parse_manual(body="Yarınki toplantı onda başlayacak arkadaşlar"))
    assert result["category"] == "Unknown"
