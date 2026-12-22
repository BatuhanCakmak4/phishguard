"""Command line interface: download, train, analyze, serve."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="phishguard")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("download", help="Açık veri setlerini indir")
    commands.add_parser("train", help="Modeli eğit, ayarla ve değerlendir")
    analyze = commands.add_parser("analyze", help="Bir .eml dosyasını analiz et")
    analyze.add_argument("file", type=Path)
    analyze.add_argument("--json", action="store_true", help="Tüm sonucu JSON olarak yaz")
    serve = commands.add_parser("serve", help="Web arayüzünü başlat")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    if args.command == "download":
        from .data.download import download_all

        download_all(config.DATA_DIR)
    elif args.command == "train":
        from .training.train import run

        run(config.DATA_DIR, config.MODEL_DIR)
    elif args.command == "analyze":
        from .detector import Detector
        from .parsing import parse_eml

        result = Detector.load().analyze(parse_eml(args.file.read_bytes()))
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"{result['category']}  risk skoru: {result['score']}/100")
            for reason in result["reasons"]:
                print(f"  [{reason['severity']}] {reason['title']}: {reason['detail']}")
            print(result["disclaimer"])
    elif args.command == "serve":
        import uvicorn

        from .api.app import create_app

        hosts = config.ALLOWED_HOSTS
        if args.host not in ("0.0.0.0", "::"):
            hosts = [*hosts, args.host]
        uvicorn.run(create_app(allowed_hosts=hosts), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
