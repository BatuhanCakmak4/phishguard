"""Score the hand-written everyday e-mails and list every wrong answer.

The benchmark is never used for training or tuning. Run it after each training:

    python scripts/benchmark.py
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from phishguard.detector import Detector
from phishguard.parsing import parse_manual

BENCHMARK = Path(__file__).resolve().parents[1] / "benchmarks" / "everyday.jsonl"


def main() -> None:
    detector = Detector.load()
    table: dict[tuple[str, str], Counter] = {}
    for line in BENCHMARK.read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        result = detector.analyze(parse_manual(item["subject"], item["body"], item["sender"]))
        table.setdefault((item["lang"], item["label"]), Counter())[result["category"]] += 1
        expected = {"legitimate": ("Legitimate",), "phishing": ("Suspicious", "Phishing")}[item["label"]]
        if result["category"] not in expected:
            print(
                f"{item['lang']} {item['label']:<10} {result['category']:<10} {result['score']} "
                f" {item['subject']}"
            )
    print()
    for (lang, label), counts in table.items():
        print(f"{lang} {label:<10} {sum(counts.values()):>3} e-posta: {dict(counts)}")


if __name__ == "__main__":
    main()
