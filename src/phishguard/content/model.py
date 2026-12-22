"""TF-IDF (1-3 grams) + Multinomial Naive Bayes with Laplace smoothing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from .preprocessing import (
    PLACEHOLDER_LABELS,
    normalize,
    normalize_turkish,
    tokenize,
    tokenize_turkish,
)

LEGITIMATE, PHISHING = 0, 1
LAPLACE_ALPHA = 1.0
# language -> (normaliser, tokeniser)
TEXT_STEPS = {"en": (normalize, tokenize), "tr": (normalize_turkish, tokenize_turkish)}


def build_pipeline(
    min_df: int = 3, max_features: int | None = 100_000, ngram_max: int = 3, language: str = "en"
) -> Pipeline:
    normalizer, tokenizer = TEXT_STEPS[language]
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    preprocessor=normalizer,
                    tokenizer=tokenizer,
                    token_pattern=None,
                    ngram_range=(1, ngram_max),
                    min_df=min_df,
                    max_df=0.9,
                    max_features=max_features,
                    sublinear_tf=True,
                    dtype=np.float64,
                ),
            ),
            # Uniform prior: the class ratio of a research corpus says nothing about a real inbox.
            ("nb", MultinomialNB(alpha=LAPLACE_ALPHA, fit_prior=False)),
        ]
    )


@dataclass
class ContentModel:
    pipeline: Pipeline
    slope: float = 1.0
    intercept: float = 0.0
    language: str = "en"

    @property
    def vectorizer(self) -> TfidfVectorizer:
        return self.pipeline.named_steps["tfidf"]

    @property
    def nb(self) -> MultinomialNB:
        return self.pipeline.named_steps["nb"]

    @classmethod
    def train(
        cls,
        texts: list[str],
        labels: list[int],
        weights: np.ndarray | None = None,
        language: str = "en",
        **params,
    ) -> ContentModel:
        """``weights`` lets a small but important source count more than its number of messages."""
        pipeline = build_pipeline(language=language, **params)
        pipeline.fit(texts, labels, nb__sample_weight=weights)
        return cls(pipeline, language=language)

    def words(self, text: str) -> list[str]:
        normalizer, tokenizer = TEXT_STEPS[self.language]
        return tokenizer(normalizer(text))

    def term_weights(self) -> np.ndarray:
        """log P(term | phishing) - log P(term | legitimate) for every vocabulary term."""
        return self.nb.feature_log_prob_[PHISHING] - self.nb.feature_log_prob_[LEGITIMATE]

    def log_odds(self, texts: list[str]) -> np.ndarray:
        matrix = self.vectorizer.transform(texts)
        bias = self.nb.class_log_prior_[PHISHING] - self.nb.class_log_prior_[LEGITIMATE]
        return np.asarray(matrix @ self.term_weights()).ravel() + bias

    def fit_scale(self, texts: list[str], labels: list[int], threshold: float | None = None) -> None:
        """Fit the log-odds to 0-100 mapping on validation data the model was not trained on.

        With ``threshold``, that log-odds value becomes a score of 50. The same score then means the
        same strictness in every language, although the models were trained on different data.
        """
        scaler = LogisticRegression(class_weight="balanced")
        scaler.fit(self.log_odds(texts).reshape(-1, 1), labels)
        self.slope, self.intercept = float(scaler.coef_[0, 0]), float(scaler.intercept_[0])
        if threshold is not None:
            self.intercept = -self.slope * threshold

    def scores(self, texts: list[str]) -> np.ndarray:
        margin = np.clip(self.slope * self.log_odds(texts) + self.intercept, -40, 40)
        return 100.0 / (1.0 + np.exp(-margin))

    def coverage(self, text: str) -> tuple[float, int]:
        """Share and number of words the model knows. Low for unsupported languages."""
        words = self.words(text)
        if not words:
            return 0.0, 0
        known = [w for w in words if w in self.vectorizer.vocabulary_]
        return len(known) / len(words), len(set(known))

    def explain(self, text: str, limit: int = 12) -> dict[str, list[dict]]:
        """Exact additive decomposition of the log-odds into per-term contributions."""
        row = self.vectorizer.transform([text]).tocsr()
        names = self.vectorizer.get_feature_names_out()
        impact = row.data * self.term_weights()[row.indices]
        spelling = self._spelling(text)
        items = [
            {
                "term": str(names[i]),
                "label": display_term(str(names[i]), spelling),
                "impact": round(float(v), 4),
            }
            for i, v in zip(row.indices, impact, strict=True)
        ]
        items.sort(key=lambda t: -t["impact"])
        return {
            "phishing": [t for t in items[:limit] if t["impact"] > 0],
            "legitimate": [t for t in items[::-1][:limit] if t["impact"] < 0],
        }

    def _spelling(self, text: str) -> dict[str, str]:
        """Shortened word -> the word as written, so explanations stay readable."""
        if self.language != "tr":
            return {}
        words = tokenize(normalize(text.replace("İ", "i").replace("I", "ı")))
        found: dict[str, str] = {}
        for word in words:
            for short in self.words(word):
                found.setdefault(short, word)
        return found

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "pipeline": self.pipeline,
                "slope": self.slope,
                "intercept": self.intercept,
                "language": self.language,
            },
            path,
            compress=3,
        )

    @classmethod
    def load(cls, path: Path) -> ContentModel:
        """Load a model you trained yourself. joblib files can run code: never load strangers'."""
        return cls(**joblib.load(path))


def display_term(term: str, spelling: dict[str, str] | None = None) -> str:
    names = (spelling or {}) | PLACEHOLDER_LABELS
    return " ".join(names.get(word, word) for word in term.split())
