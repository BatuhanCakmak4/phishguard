import numpy as np
import pytest

from phishguard.content.analyzer import analyze_content, choose_model
from phishguard.content.model import ContentModel
from phishguard.content.preprocessing import (
    detect_language,
    drop_footers,
    normalize,
    normalize_turkish,
    tokenize,
    tokenize_turkish,
)
from phishguard.data.notices import clean, template_text
from phishguard.data.split import source_kind
from phishguard.schemas import ParsedEmail
from phishguard.training.tune import guarded_threshold

PHISH = [
    "Hesabınız askıya alındı, hemen şifrenizi doğrulayın",
    "Kart bilgilerinizi güncelleyin, aksi halde hesabınız kapatılacaktır",
    "Şüpheli giriş tespit edildi, hesabınızı hemen doğrulayın",
]
HAM = [
    "Merhaba, toplantı notlarını ekte paylaşıyorum, iyi çalışmalar",
    "Siparişiniz kargoya verildi, bizi tercih ettiğiniz için teşekkür ederiz",
    "Yarınki sunum için rakamları tabloya ekler misiniz, teşekkürler",
]


@pytest.fixture(scope="module")
def turkish() -> ContentModel:
    model = ContentModel.train(PHISH + HAM, [1] * 3 + [0] * 3, language="tr", min_df=1)
    model.slope = 8.0
    return model


@pytest.mark.parametrize(
    ("text", "language"),
    [
        ("Hesabınızda yeni bir cihazdan oturum açıldı", "tr"),
        ("Sayin musterimiz, hesabiniz icin yeni bir bildirim olusturuldu", "tr"),
        ("There is a new sign-in to your account from this device", "en"),
        ("Sua conta foi bloqueada hoje por motivos de segurança", None),
        ("Votre compte a été suspendu, veuillez confirmer vos informations", None),
    ],
)
def test_language_detection(text, language):
    assert detect_language(tokenize(normalize(text))) == language


def test_turkish_spelling_variants_become_one_word():
    variants = ("ŞİFRENİZİ", "şifrenizi", "sifrenizi", "Şifreniz")
    assert len({tuple(tokenize_turkish(normalize_turkish(v))) for v in variants}) == 1


def test_turkish_text_is_scored_and_explained_as_written(model, turkish):
    models = {"en": model, "tr": turkish}
    email = ParsedEmail(body="Hesabınız askıya alındı, şifrenizi hemen doğrulayın")
    assert choose_model(models, email.body) is turkish
    result = analyze_content(models, email)
    assert result.available and result.score > 50
    assert result.details["language"] == "tr"
    labels = " ".join(term["label"] for term in result.details["terms"]["phishing"])
    assert "hesabınız" in labels and "şifrenizi" in labels


def test_saved_turkish_model_keeps_its_language(turkish, tmp_path):
    turkish.save(tmp_path / "m.joblib")
    assert ContentModel.load(tmp_path / "m.joblib").language == "tr"


def test_footers_are_dropped_but_cannot_hide_the_message():
    text = "Verify your account now.\nYou may unsubscribe at any time.\n© 2026 Shop. All rights reserved."
    left = normalize(text)
    assert "verify your account now" in left
    assert "unsubscribe" not in left and "rights" not in left
    hidden = "verify your account " * 30 + "unsubscribe"
    assert len(drop_footers(hidden)) > len(hidden) - 100


def test_template_code_is_removed():
    assert clean("Hi %{name}, see [this](%{base_url}/x)") == "Hi , see [this](https://example.com/x/x)"
    source = "<?php esc_html_e( 'Your order is on its way.', 'shop' ); ?>{% if x %}<b>Thanks</b>{% endif %}"
    assert template_text(source).split() == "Your order is on its way. Thanks".split()


def test_every_kind_of_legitimate_mail_has_its_own_limit():
    values = np.concatenate([np.zeros(1000), np.full(20, 70.0), np.full(5, 90.0)])
    labels = np.concatenate([np.zeros(1020, int), np.ones(5, int)])
    groups = np.array(["en/corpus"] * 1000 + ["en/notice"] * 20 + ["en/corpus"] * 5)
    # Twenty flagged notices are under 2% of all mail, but they are all of the notices.
    assert guarded_threshold(values, labels, groups, {"corpus": 0.02, "notice": 0.05}) == 70
    assert source_kind("other_notices_tr") == "notice"
