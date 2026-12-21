"""Download the public corpora. Every source and licence is described in docs/DATASET.md."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

SPAMASSASSIN = "https://spamassassin.apache.org/old/publiccorpus/"
NAZARIO = "https://monkey.org/~jose/phishing/"
ZENODO = "https://zenodo.org/api/records/8339691/files/{}/content"
PHISHING_POT = "https://github.com/rf-peixoto/phishing_pot"
PHISHING_POT_COMMIT = "9bd4695f987b79e67d72c3b274aa91458b041b52"

FILES: dict[str, str] = {
    **{
        f"spamassassin/{n}": SPAMASSASSIN + n
        for n in ("20030228_easy_ham.tar.bz2", "20030228_easy_ham_2.tar.bz2", "20030228_hard_ham.tar.bz2")
    },
    **{
        f"nazario/{n}": NAZARIO + n
        for n in (
            "phishing0.mbox",
            "phishing1.mbox",
            "phishing2.mbox",
            "phishing3.mbox",
            *(f"phishing-{year}" for year in range(2015, 2026)),
        )
    },
    **{f"zenodo/{n}": ZENODO.format(n) for n in ("Enron.csv", "CEAS_08.csv", "TREC_07.csv")},
}
MD5 = {
    "zenodo/Enron.csv": "10489e0fdcc8af6fe62135c689367d40",
    "zenodo/CEAS_08.csv": "1f0d59191eec892a709995d48cd8decb",
    "zenodo/TREC_07.csv": "e5a5ae0de1580965191cb32806dc0dae",
}


def _md5(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "md5").hexdigest()


def _fetch(url: str, target: Path, attempts: int = 4) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "phishguard-dataset-downloader"})
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=300) as response, target.open("wb") as out:
                shutil.copyfileobj(response, out)
            return
        except (TimeoutError, urllib.error.URLError):
            if attempt == attempts:
                raise
            time.sleep(5 * attempt)


def download_all(data_dir: Path) -> None:
    raw = data_dir / "raw"
    for name, url in FILES.items():
        target = raw / name
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"indiriliyor: {name}", flush=True)
        partial = target.with_name(target.name + ".part")
        _fetch(url, partial)
        if name in MD5 and _md5(partial) != MD5[name]:
            partial.unlink()
            raise RuntimeError(f"MD5 doğrulaması başarısız: {name}")
        partial.rename(target)

    pot = raw / "phishing_pot"
    if not pot.exists():
        print("indiriliyor: phishing_pot (yaklaşık 1,5 GB)", flush=True)
        # A fixed commit keeps the experiment repeatable while the repository grows.
        subprocess.run(["git", "init", "-q", str(pot)], check=True)
        subprocess.run(
            ["git", "-C", str(pot), "fetch", "-q", "--depth", "1", PHISHING_POT, PHISHING_POT_COMMIT],
            check=True,
        )
        subprocess.run(["git", "-C", str(pot), "checkout", "-q", "FETCH_HEAD"], check=True)
