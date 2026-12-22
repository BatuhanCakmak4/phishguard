import pandas as pd
import pytest

from phishguard.content.model import ContentModel
from phishguard.detector import Detector
from phishguard.scoring.hybrid import ScoringConfig

# Tiny hand-written texts. They only test the code paths; the real model uses real e-mails.
PHISH = [
    "Urgent action required: verify your account now or it will be suspended",
    "Your account has been suspended, click here to confirm your identity",
    "Unusual login activity detected, verify your account and update your payment information",
    "Your password has expired, click here to update your password now",
    "Dear customer, confirm your account information within 24 hours or your account will be closed",
    "Immediate response required: update your payment information to keep your account",
]
HAM = [
    "Hi team, the meeting notes from yesterday are attached, let me know what you think",
    "Can you review the patch for the parser before the release on Friday, thanks",
    "The mailing list archive has moved, please see the project page for the new address",
    "Lunch on Thursday works for me, the usual place at noon, see you there",
    "I ran the tests on the new kernel and the build works, notes are attached",
    "Thanks for the report, the project meeting is on Friday and the agenda is attached",
]


@pytest.fixture(scope="session")
def model() -> ContentModel:
    model = ContentModel.train(PHISH + HAM, [1] * len(PHISH) + [0] * len(HAM), min_df=1)
    model.slope = 8.0
    return model


@pytest.fixture(scope="session")
def detector(model) -> Detector:
    return Detector({"en": model}, ScoringConfig())


@pytest.fixture
def corpus() -> pd.DataFrame:
    from phishguard.content.preprocessing import tokenize
    from phishguard.data.grouping import minhash

    words = "alpha bravo carol delta early frank green hotel india julia kilos limas metro november".split()
    rows = []
    for source, label, base in (("a", 1, PHISH), ("b", 0, HAM), ("trec07_ham", 0, HAM)):
        for i in range(60):
            extra = " ".join(
                words[(i * k + k) % len(words)] + words[(i + k) % len(words)] for k in range(1, 9)
            )
            text = f"{base[i % len(base)]} {source} {extra} {'x' * (i % 20 + 2)}"
            rows.append(
                {
                    "source": source,
                    "label": label,
                    "language": "en",
                    "text": text,
                    "url_score": 40.0 * label,
                    "header_score": None,
                    "signature": minhash(tokenize(text)),
                }
            )
    return pd.DataFrame(rows)
