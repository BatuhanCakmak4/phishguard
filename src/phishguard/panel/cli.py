"""Command line of the IT panel: serve, demo, add-user, remove-user, drills."""

from __future__ import annotations

import argparse
import getpass
import os
import sys
import tempfile
from pathlib import Path

from . import drill_mail
from .drill_store import DrillStore
from .security import MIN_PASSWORD
from .store import Store


def _ask_password() -> str | None:
    if not sys.stdin.isatty():  # for scripts: the password comes from a pipe
        password = sys.stdin.readline().rstrip("\n")
    else:
        password = getpass.getpass("Parola: ")
        if getpass.getpass("Parola (tekrar): ") != password:
            print("Parolalar aynı değil.", file=sys.stderr)
            return None
    if len(password) < MIN_PASSWORD:
        print(f"Parola en az {MIN_PASSWORD} karakter olmalı.", file=sys.stderr)
        return None
    return password


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="phishguard-panel", description="PhishGuard bilgi işlem paneli")
    default_db = os.environ.get("PHISHGUARD_PANEL_DB", "instance/panel.db")
    parser.add_argument("--db", type=Path, default=Path(default_db), help="Veritabanı dosyası")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="Paneli başlat")
    demo = commands.add_parser("demo", help="Paneli uydurma verilerle, yalnızca bu bilgisayarda başlat")
    serve.add_argument("--host", default="127.0.0.1")
    for command in (serve, demo):
        command.add_argument("--port", type=int, default=8100)
    add = commands.add_parser("add-user", help="Kullanıcı ekle ya da parolasını değiştir")
    add.add_argument("name")
    remove = commands.add_parser("remove-user", help="Kullanıcıyı sil")
    remove.add_argument("name")
    drills = commands.add_parser("drills", help="Kullanıcıya tatbikat yetkisi ver")
    drills.add_argument("name")
    drills.add_argument("--off", action="store_true", help="Yetkiyi geri al")
    args = parser.parse_args(argv)

    if args.command == "demo":
        import uvicorn

        from . import demo as data
        from .app import create_app

        with tempfile.TemporaryDirectory() as folder:
            app = create_app(Path(folder) / "demo.db", ["127.0.0.1", "localhost"], data.DRILL_OPTIONS)
            data.fill(app.state.store)
            data.fill_drills(app.state.drills.store)
            print(f"http://localhost:{args.port}  Kullanıcı: {data.USER}  Parola: {data.PASSWORD}")
            uvicorn.run(app, host="127.0.0.1", port=args.port, server_header=False)
        return 0

    if args.command == "serve":
        import uvicorn

        from .app import create_app

        extra = [h.strip() for h in os.environ.get("PHISHGUARD_PANEL_HOSTS", "").split(",") if h.strip()]
        try:
            options = {
                "server": drill_mail.mail_server(os.environ),
                "link_base": drill_mail.drill_url(os.environ),
            }
        except drill_mail.ConfigError as error:
            print(error, file=sys.stderr)
            return 1
        app = create_app(args.db, ["127.0.0.1", "localhost", *extra], options)
        if not app.state.store.users():
            print("Henüz kullanıcı yok. Eklemek için: phishguard-panel add-user AD", file=sys.stderr)
        # One process: the rate limits are kept in memory.
        uvicorn.run(app, host=args.host, port=args.port, workers=1, server_header=False)
        return 0

    name = args.name.strip().lower()
    if not name or len(name) > 100:
        print("Geçersiz kullanıcı adı.", file=sys.stderr)
        return 1
    store = Store(args.db)
    if args.command == "drills":
        if name not in store.users():
            print("Böyle bir kullanıcı yok.", file=sys.stderr)
            return 1
        DrillStore(store).set_manager(name, not args.off)
        print(f"{name} artık tatbikat {'yapamaz' if args.off else 'yapabilir'}.")
        return 0
    if args.command == "add-user":
        password = _ask_password()
        if password is None:
            return 1
        store.set_password(name, password)
        print(f"{name} kaydedildi.")
    elif not store.remove_user(name):
        print("Böyle bir kullanıcı yok.", file=sys.stderr)
        return 1
    else:
        print(f"{name} silindi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
