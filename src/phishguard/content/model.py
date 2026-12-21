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

from .preprocessing import PLACEHOLDER_LABELS, normalize, tokenize

LEGITIMATE, PHISHING = 0, 1
LAPLACE_ALPHA = 1.0


def build_pipeline(min_df: int = 3, max_features: int | None = 100_000, ngram_max: int = 3) -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    preprocessor=normalize,
                    tokenizer=tokenize,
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

    @property
    def vectorizer(self) -> TfidfVectorizer:
        return self.pipeline.named_steps["tfidf"]

    @property
    def nb(self) -> MultinomialNB:
        return self.pipeline.named_steps["nb"]

    @classmethod
    def train(cls, texts: list[str], labels: list[int], **params) -> ContentModel:
        pipeline = build_pipeline(**params)
        pipeline.fit(texts, labels)
        return cls(pipeline)

    def term_weights(self) -> np.ndarray:
        """log P(term | phishing) - log P(term | legitimate) for every vocabulary term."""
        return self.nb.feature_log_prob_[PHISHING] - self.nb.feature_log_prob_[LEGITIMATE]

    def log_odds(self, texts: list[str]) -> np.ndarray:
        matrix = self.vectorizer.transform(texts)
        bias = self.nb.class_log_prior_[PHISHING] - self.nb.class_log_prior_[LEGITIMATE]
        return np.asarray(matrix @ self.term_weights()).ravel() + bias

    def fit_scale(self, texts: list[str], labels: list[int]) -> None:
        """Fit the log-odds to 0-100 mapping on validation data the model was not trained on."""
        scaler = LogisticRegression(class_weight="balanced")
        scaler.fit(self.log_odds(texts).reshape(-1, 1), labels)
        self.slope, self.intercept = float(scaler.coef_[0, 0]), float(scaler.intercept_[0])

    def scores(self, texts: list[str]) -> np.ndarray:
        margin = np.clip(self.slope * self.log_odds(texts) + self.intercept, -40, 40)
        return 100.0 / (1.0 + np.exp(-margin))

    def coverage(self, text: str) -> tuple[float, int]:
        """Share and number of words the model knows. Low for unsupported languages."""
        words = tokenize(normalize(text))
        if not words:
            return 0.0, 0
        known = [w for w in words if w in self.vectorizer.vocabulary_]
        return len(known) / len(words), len(set(known))

    def explain(self, text: str, limit: int = 12) -> dict[str, list[dict]]:
        """Exact additive decomposition of the log-odds into per-term contributions."""
        row = self.vectorizer.transform([text]).tocsr()
        names = self.vectorizer.get_feature_names_out()
        impact = row.data * self.term_weights()[row.indices]
        items = [
            {"term": str(names[i]), "label": display_term(str(names[i])), "impact": round(float(v), 4)}
            for i, v in zip(row.indices, impact, strict=True)
        ]
        items.sort(key=lambda t: -t["impact"])
        return {
            "phishing": [t for t in items[:limit] if t["impact"] > 0],
            "legitimate": [t for t in items[::-1][:limit] if t["impact"] < 0],
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {"pipeline": self.pipeline, "slope": self.slope, "intercept": self.intercept},
            path,
            compress=3,
        )

    @classmethod
    def load(cls, path: Path) -> ContentModel:
        """Load a model you trained yourself. joblib files can run code: never load strangers'."""
        return cls(**joblib.load(path))


def display_term(term: str) -> str:
    return " ".join(PLACEHOLDER_LABELS.get(word, word) for word in term.split())
