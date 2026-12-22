"""FastAPI application of the IT panel.

/api/v1/*     used by the extension; needs a key that can only send (docs/PANEL_API.md)
/api/panel/*  used by the panel's own pages; needs a signed-in user
/b/*          the page behind the link of a phishing drill; open to everyone
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints

from . import drills as drill_module
from . import security
from .drill_store import DrillStore
from .store import SESSION_HOURS, Store, _iso, _now

STATIC_DIR = Path(__file__).parent / "static"
COOKIE = "phishguard_panel"
MAX_BODY = 1024 * 1024
MAX_REPORTS_PER_DAY = 5_000
_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
_LOCAL = {"localhost", "127.0.0.1"}
_DRILL_FILES = {"/static/drill-page.css", "/static/drill-page.js", "/static/icon.svg"}

Name = Annotated[str, StringConstraints(max_length=300)]
HeaderName = Annotated[str, StringConstraints(max_length=100)]
HeaderValue = Annotated[str, StringConstraints(max_length=4_000)]
MethodCode = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,40}$")]
Number = Annotated[int, Field(ge=0, le=100_000)]


class Link(BaseModel):
    url: str = Field(max_length=4_000)
    text: str | None = Field(default=None, max_length=500)


class ReportedEmail(BaseModel):
    subject: str = Field(default="", max_length=1_000)
    sender: str = Field(default="", max_length=1_000, alias="from")
    body: str = Field(default="", max_length=100_000)
    links: list[Link] = Field(default=[], max_length=200)
    attachments: list[Name] = Field(default=[], max_length=50)
    headers: dict[HeaderName, Annotated[list[HeaderValue], Field(max_length=50)]] = Field(
        default={}, max_length=60
    )


class Reason(BaseModel):
    module: str = Field(max_length=40)
    code: str = Field(max_length=40)
    severity: Literal["high", "medium", "low", "info"]
    title: str = Field(max_length=300)
    detail: str = Field(default="", max_length=5_000)


class Assessment(BaseModel):
    score: float | None = Field(ge=0, le=100, allow_inf_nan=False)
    category: Literal["Legitimate", "Suspicious", "Phishing", "Unknown"]
    reasons: list[Reason] = Field(default=[], max_length=60)


class Report(BaseModel):
    id: UUID
    reporter: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=320)] = ""
    note: str = Field(default="", max_length=1_000)
    source: Literal["gmail", "outlook"]
    extension_version: str = Field(default="", max_length=40)
    email: ReportedEmail
    assessment: Assessment | None = None


class DayCounts(BaseModel):
    day: date
    batch: UUID
    checked: Number
    phishing: Number = 0
    suspicious: Number = 0
    unknown: Number = 0
    false_alarms: Number = 0
    methods: dict[MethodCode, Number] = Field(default={}, max_length=60)


class Counts(BaseModel):
    days: list[DayCounts] = Field(max_length=31)


class SignIn(BaseModel):
    name: str = Field(max_length=100)
    password: str = Field(max_length=1_000)


class NewPassword(BaseModel):
    current: str = Field(max_length=1_000)
    new: str = Field(min_length=security.MIN_PASSWORD, max_length=1_000)


class StatusChange(BaseModel):
    status: Literal["new", "malicious", "harmless"]
    copies: bool = False


class NewKey(BaseModel):
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Settings(BaseModel):
    report_days: Literal[30, 90, 180, 365]


class Reporter(BaseModel):
    reporter: str = Field(min_length=1, max_length=320)


def signed_in(request: Request) -> str:
    user = request.app.state.store.session_user(request.cookies.get(COOKIE, ""))
    if user is None:
        raise HTTPException(401, "Oturum açmanız gerekiyor.")
    return user


User = Annotated[str, Depends(signed_in)]


def create_app(
    db_path: Path, allowed_hosts: list[str], drill_options: dict[str, Any] | None = None
) -> FastAPI:
    """drill_options: arguments of drills.Drills, such as the mail server."""
    store = Store(db_path)
    drills = drill_module.Drills(DrillStore(store), **(drill_options or {}))
    # An own address for drill links shows only the drill page, never the panel.
    drill_host = urlsplit(drills.link_base or "").hostname
    if drill_host in allowed_hosts:
        drill_host = None
    limiter = security.RateLimiter()
    # Checked when the name is unknown, so that both cases take equally long.
    no_user = security.hash_password(security.new_token())

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI):
        async def purge_hourly() -> None:
            while True:
                with contextlib.suppress(Exception):  # a busy database: the next round tries again
                    await asyncio.to_thread(store.purge)
                    await asyncio.to_thread(drills.store.purge)
                await asyncio.sleep(3600)

        async def send_drills() -> None:
            while True:
                try:
                    wait = await asyncio.to_thread(drills.send_waiting)
                except Exception:
                    logging.getLogger("uvicorn.error").exception("Sending a drill failed")
                    wait = 60
                await asyncio.sleep(wait)

        tasks = [asyncio.create_task(purge_hourly()), asyncio.create_task(send_drills())]
        yield
        for task in tasks:
            task.cancel()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store = store
    app.state.drills = drills

    @app.middleware("http")
    async def protect(request: Request, call_next):
        path = request.url.path
        for_extension = path.startswith("/api/v1/")
        length = request.headers.get("content-length", "0")
        changes = path.startswith("/api/panel/") and request.method != "GET"
        on_drill_host = drill_host is not None and request.url.hostname == drill_host
        if on_drill_host and not path.startswith(drill_module.PATH) and path not in _DRILL_FILES:
            response = Response(status_code=404)
        elif for_extension and request.method == "OPTIONS":
            response = Response(status_code=204)
            response.headers["Access-Control-Allow-Methods"] = "GET, POST"
            response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
            response.headers["Access-Control-Max-Age"] = "86400"
        elif "transfer-encoding" in request.headers:
            response = JSONResponse({"detail": "Content-Length gerekli."}, 411)
        elif not length.isdigit() or int(length) > MAX_BODY:
            response = JSONResponse({"detail": "İstek çok büyük."}, 413)
        # Another site can neither set this header nor use the cookie, which is SameSite=Strict.
        elif changes and "x-phishguard" not in request.headers:
            response = JSONResponse({"detail": "İstek reddedildi."}, 403)
        else:
            response = await call_next(request)
        if for_extension:  # no cookies are used here, the key is the protection
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Expose-Headers"] = "Retry-After"
        response.headers["Content-Security-Policy"] = _CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store" if path.startswith("/api/") else "no-cache"
        return response

    # Without this check a web page could point its own domain at the panel (DNS rebinding).
    hosts = [*allowed_hosts, drill_host] if drill_host else allowed_hosts
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, error: RequestValidationError) -> JSONResponse:
        # The default answer repeats the input, which may be a password or somebody's mail.
        problems = [{"field": ".".join(map(str, e["loc"][1:])), "problem": e["msg"]} for e in error.errors()]
        return JSONResponse({"detail": "Geçersiz veri.", "problems": problems[:20]}, 422)

    def limit(name: str, count: int, seconds: int) -> None:
        wait = limiter.retry_after(name, count, seconds)
        if wait:
            message = "Çok fazla istek. Biraz sonra yeniden deneyin."
            raise HTTPException(429, message, {"Retry-After": str(wait)})

    def client(request: Request) -> str:
        return request.client.host if request.client else ""

    # Extension

    def sender(request: Request) -> None:
        ip = client(request)
        limit(f"key:{ip}", 100, 900)
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not store.use_key(token.strip()):
            limiter.add(f"key:{ip}")
            raise HTTPException(401, "Anahtar geçersiz.")

    @app.get("/api/v1/ping", dependencies=[Depends(sender)])
    def ping() -> dict:
        return {"status": "ok", "api": 1}

    # Limits are per address, and a whole office can share one address.
    @app.post("/api/v1/reports", dependencies=[Depends(sender)])
    def add_report(report: Report, request: Request, response: Response) -> dict:
        name = f"reports:{client(request)}"
        limit(name, 60, 60)
        limiter.add(name)
        if store.reports_since(24) >= MAX_REPORTS_PER_DAY:
            raise HTTPException(429, "Günlük bildirim sınırı doldu.", {"Retry-After": "3600"})
        data = report.model_dump(mode="json", by_alias=True)
        number, only_drill = drills.recognise(data["email"], data["note"])
        if only_drill:  # noticed and counted; the text is already known, so nothing is stored
            response.status_code = 201
            return {"id": str(report.id), "received_at": _iso(_now()), "drill": True}
        if number is not None:
            data["drill"] = number
        received, new = store.add_report(data)
        response.status_code = 201 if new else 200
        return {"id": str(report.id), "received_at": received}

    @app.post("/api/v1/counts", dependencies=[Depends(sender)])
    def add_counts(counts: Counts, request: Request) -> dict:
        name = f"counts:{client(request)}"
        limit(name, 600, 60)
        limiter.add(name)
        today = datetime.now().date()
        # One day ahead is allowed for employees in another time zone.
        fresh = [d for d in counts.days if today - timedelta(days=31) <= d.day <= today + timedelta(days=1)]
        return {"stored": store.add_counts([d.model_dump(mode="json") for d in fresh])}

    # Panel: sign-in

    def verify(request: Request, name: str, password: str) -> None:
        ip = client(request)
        limits = ((f"login:{ip}:{name}", 10), (f"login-ip:{ip}", 50), (f"login-name:{name}", 100))
        for key, count in limits:
            limit(key, count, 900)
        stored = store.password_of(name)
        if not security.check_password(password, stored or no_user) or stored is None:
            for key, _ in limits:
                limiter.add(key)
            raise HTTPException(403, "Kullanıcı adı veya parola yanlış.")
        limiter.clear(limits[0][0])

    def give_session(request: Request, response: Response, name: str) -> None:
        response.set_cookie(
            COOKIE,
            store.start_session(name),
            max_age=SESSION_HOURS * 3600,
            httponly=True,
            samesite="strict",
            secure=request.url.hostname not in _LOCAL,
        )

    @app.post("/api/panel/login")
    def login(body: SignIn, request: Request, response: Response) -> dict:
        name = body.name.strip().lower()
        verify(request, name, body.password)
        give_session(request, response, name)
        return {"user": name}

    @app.post("/api/panel/logout", status_code=204)
    def logout(request: Request, response: Response) -> None:
        store.end_session(request.cookies.get(COOKIE, ""))
        response.delete_cookie(COOKIE)

    @app.get("/api/panel/me")
    def me(user: User) -> dict:
        return {"user": user}

    @app.post("/api/panel/password", status_code=204)
    def change_password(body: NewPassword, user: User, request: Request, response: Response) -> None:
        verify(request, user, body.current)
        store.set_password(user, body.new)
        give_session(request, response, user)

    # Panel: reports and counts

    @app.get("/api/panel/summary")
    def summary(user: User, days: Literal["7", "30", "90"] = "7") -> dict:
        return store.summary(int(days))

    @app.get("/api/panel/reports")
    def list_reports(
        user: User,
        status: Literal["new", "malicious", "harmless"] | None = None,
        q: Annotated[str, Query(max_length=200)] = "",
        limit: Annotated[int, Query(ge=1, le=100)] = 25,
        offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
    ) -> dict:
        return store.list_reports(status, q.strip(), limit, offset)

    @app.get("/api/panel/reports/{number}")
    def get_report(number: int, user: User) -> dict:
        report = store.get_report(number)
        if report is None:
            raise HTTPException(404, "Bildirim bulunamadı.")
        return report

    @app.post("/api/panel/reports/{number}/status", status_code=204)
    def set_status(number: int, change: StatusChange, user: User) -> None:
        if not store.set_status(number, change.status, user, change.copies):
            raise HTTPException(404, "Bildirim bulunamadı.")

    @app.delete("/api/panel/reports/{number}", status_code=204)
    def delete_report(number: int, user: User) -> None:
        if not store.delete_report(number):
            raise HTTPException(404, "Bildirim bulunamadı.")

    @app.post("/api/panel/reports/delete-reporter")
    def delete_reporter(body: Reporter, user: User) -> dict:
        drills.store.forget_address(body.reporter.strip().lower())
        return {"deleted": store.delete_reporter(body.reporter)}

    # Panel: settings

    @app.get("/api/panel/settings")
    def get_settings(user: User) -> dict:
        return {"report_days": store.report_days(), "keys": store.keys(), "users": store.users()}

    @app.post("/api/panel/settings", status_code=204)
    def save_settings(settings: Settings, user: User) -> None:
        store.set_report_days(settings.report_days)
        store.purge()

    @app.post("/api/panel/keys", status_code=201)
    def add_key(body: NewKey, user: User) -> dict:
        return {"key": store.add_key(body.label)}

    @app.delete("/api/panel/keys/{key_id}", status_code=204)
    def remove_key(key_id: int, user: User) -> None:
        if not store.remove_key(key_id):
            raise HTTPException(404, "Anahtar bulunamadı.")

    app.include_router(drill_module.panel_routes(drills, signed_in, limiter))
    app.include_router(drill_module.link_routes(drills))
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app
