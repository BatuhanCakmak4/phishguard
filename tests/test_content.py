import numpy as np
import pytest

from phishguard.content.analyzer import analyze_content, is_supported
from phishguard.content.cues import find_cues
from phishguard.content.preprocessing import normalize, tokenize
from phishguard.schemas import ParsedEmail


def test_normalize_replaces_volatile_strings():
    text = normalize("Pay $1,200 to a.b@evil.com at https://evil.com/x?id=1 before 12/05")
    assert text == "pay moneytoken to emailtoken at urltoken before numtoken"


def test_normalize_removes_invisible_characters():
    assert normalize("ver\u200bify\u00ad me") == "verify me"


def test_tokenize_keeps_stop_words_and_drops_single_letters():
    assert tokenize("your account has a problem") == ["your", "account", "has", "problem"]


def test_laplace_smoothing_matches_the_formula(model):
    """Recompute log P(t|c) = log((N_tc + 1) / (N_c + |V|)) by hand."""
    counts = model.nb.feature_count_
    expected = np.log((counts + 1) / (counts.sum(axis=1, keepdims=True) + counts.shape[1]))
    np.testing.assert_allclose(model.nb.feature_log_prob_, expected)


def test_unigram_bigram_trigram_are_in_the_vocabulary(model):
    lengths = {len(t.split()) for t in model.vectorizer.vocabulary_}
    assert lengths == {1, 2, 3}


def test_log_odds_agree_with_scikit_learn(model):
    text = ["please verify your account"]
    joint = model.pipeline.predict_log_proba(text)[0]
    assert model.log_odds(text)[0] == pytest.approx(joint[1] - joint[0])


def test_contributions_add_up_to_the_log_odds(model):
    text = "please verify your account before the meeting"
    parts = model.explain(text, limit=1000)
    total = sum(t["impact"] for t in parts["phishing"] + parts["legitimate"])
    assert total == pytest.approx(model.log_odds([text])[0], abs=1e-2)


def test_phishing_scores_higher_than_legitimate(model):
    phish, ham = model.scores(["verify your account, click here", "meeting notes are attached for Friday"])
    assert phish > 50 > ham


def test_unknown_language_is_not_scored(model):
    result = analyze_content(
        {"en": model}, ParsedEmail(body="Yarınki toplantı saat onda başlayacak arkadaşlar")
    )
    assert not result.available
    assert result.findings[0].code == "low_coverage"


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Urgent action required", "cue_urgency"),
        ("Your account has been suspended", "cue_threat"),
        ("Please confirm your identity", "cue_verification"),
        ("Your password has expired", "cue_credentials"),
        ("Update your payment information", "cue_payment"),
        ("Click here to continue", "cue_click"),
        ("Hesabınız askıya alındı", "cue_threat"),
    ],
)
def test_cues_are_named_but_carry_no_points(text, code):
    cues = {c.code: c for c in find_cues(text)}
    assert code in cues
    assert cues[code].points == 0


def test_foreign_text_with_an_english_footer_is_not_scored(model, monkeypatch):
    monkeypatch.setattr(type(model), "coverage", lambda self, text: (0.9, 20))
    german = "Hallo Kunde und Freund wir verlosen heute einen Gutschein im Wert von vielen Euro "
    assert not is_supported(model, german * 2 + "click here to remove yourself")
    assert is_supported(model, "this is the notice that we sent to you about your account for this year")
