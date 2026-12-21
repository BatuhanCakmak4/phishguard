from phishguard import config
from phishguard.content.preprocessing import english_ratio, tokenize
from phishguard.data.corpus import _record
from phishguard.data.grouping import group_near_duplicates, minhash
from phishguard.data.split import assign_splits
from phishguard.detector import Detector
from phishguard.schemas import ParsedEmail
from phishguard.training.train import train_from_frame


def test_near_duplicates_are_grouped():
    base = (
        "dear customer your account has been limited please confirm the details we have on file for you today"
    )
    other = (
        "the release notes for the next version are ready and we would like some more review before friday"
    )
    groups = group_near_duplicates([minhash(tokenize(t)) for t in (base, base + " ref abc", other)])
    assert groups[0] == groups[1] != groups[2]


def test_no_group_crosses_splits(corpus):
    data = assign_splits(corpus, 1000, seed=1)
    assert (data.groupby("group")["split"].nunique() == 1).all()
    assert set(data.loc[data["source"] == "trec07_ham", "split"]) <= {"external"}
    held_out = data[data["split"] != "train"]
    assert held_out["group"].is_unique


def test_collection_artefacts_are_removed():
    record = _record(
        ParsedEmail(body="Dear phishing@pot, this is the notice for you about your jose account"), "x", 1
    )
    assert "pot" not in record["text"].split() and "jose" not in record["text"]


def test_english_ratio():
    assert english_ratio("this is the account that you have".split()) > 0.5
    assert english_ratio("sua conta foi bloqueada hoje".split()) == 0


def test_training_writes_a_loadable_model(corpus, tmp_path):
    metrics = train_from_frame(corpus, {}, tmp_path, grid={"min_df": [1], "max_features": [5000]})
    assert metrics["evaluations"][0]["confusion"]
    assert (tmp_path / config.METRICS_FILE).exists()
    detector = Detector.load(tmp_path)
    assert detector.analyze(ParsedEmail(body="verify your account now or it will be suspended"))["score"] > 0
