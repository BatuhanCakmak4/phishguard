"""FastAPI application: JSON API plus the static dashboard."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from .. import __version__, config
from ..detector import Detector, ModelNotTrainedError
from ..parsing import parse_eml, parse_manual
from ..schemas import ParsedEmail
from ..storage.history import History

STATIC_DIR = Path(__file__).parent / "static"
_CSP = (
    "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; "
    "frame-ancestors 'none'; form-action 'self'"
)


class ManualEmail(BaseModel):
    subject: str = Field(default="", max_length=1_000)
    body: str = Field(default="", max_length=config.MAX_TEXT_CHARS)
    sender: str = Field(default="", max_length=500)
    reply_to: str = Field(default="", max_length=500)
    source: Literal["manual", "gmail"] = "manual"  # "gmail" is sent by the browser extension

    @model_validator(mode="after")
    def _not_empty(self) -> ManualEmail:
        if not (self.subject.strip() or self.body.strip()):
            raise ValueError("Konu veya içerik girilmelidir.")
        return self


def create_app(
    detector: Detector | None = None,
    db_path: Path | None = None,
    model_dir: Path | None = None,
    allowed_hosts: list[str] | None = None,
) -> FastAPI:
    directory = model_dir or config.MODEL_DIR

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.history = History(db_path or config.DB_PATH)
        app.state.detector = detector
        if detector is None:
            try:
                app.state.detector = Detector.load(directory)
            except ModelNotTrainedError:
                pass  # The UI still opens and /api/health reports the missing model.
        yield

    app = FastAPI(title="PhishGuard", version=__version__, lifespan=lifespan)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        if not request.url.path.startswith(("/docs", "/redoc")):
            response.headers["Content-Security-Policy"] = _CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        # Pages are revalidated on every visit, or browsers keep showing the old ones after an update.
        # API answers hold private mail and are not kept at all.
        private = request.url.path.startswith("/api/")
        response.headers["Cache-Control"] = "no-store" if private else "no-cache"
        return response

    # The history holds private mail. Without this check a web page could point its own domain at
    # 127.0.0.1 (DNS rebinding) and read it.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts or config.ALLOWED_HOSTS)

    def run(email: ParsedEmail, source: str) -> dict:
        if app.state.detector is None:
            raise HTTPException(503, "Model henüz eğitilmedi. 'phishguard train' çalıştırın.")
        result = app.state.detector.analyze(email)
        analysis_id, created = app.state.history.add(result, source)
        return result | {"id": analysis_id, "created_at": created, "source": source}

    # Plain "def" endpoints run in a thread pool, so analysis does not block the event loop.
    @app.post("/api/analyze")
    def analyze(payload: ManualEmail) -> dict:
        email = parse_manual(payload.subject, payload.body, payload.sender, payload.reply_to)
        return run(email, payload.source)

    @app.post("/api/analyze/eml")
    def analyze_eml(file: UploadFile = File(...)) -> dict:  # noqa: B008
        raw = file.file.read(config.MAX_EML_BYTES + 1)
        if len(raw) > config.MAX_EML_BYTES:
            raise HTTPException(413, "Dosya 5 MB sınırını aşıyor.")
        email = parse_eml(raw)
        if not (email.header("from") or email.header("subject") or email.header("received")):
            raise HTTPException(422, "Dosya geçerli bir EML gibi görünmüyor.")
        return run(email, "eml")

    @app.get("/api/history")
    def history(
        limit: int = Query(20, ge=1, le=100),
        offset: int = Query(0, ge=0),
        category: Literal["Legitimate", "Suspicious", "Phishing", "Unknown"] | None = None,
        q: str | None = Query(None, max_length=200),
    ) -> dict:
        store: History = app.state.history
        return store.list(limit, offset, category, q) | {"stats": store.stats()}

    @app.get("/api/history/{analysis_id}")
    def history_item(analysis_id: int) -> dict:
        item = app.state.history.get(analysis_id)
        if item is None:
            raise HTTPException(404, "Analiz bulunamadı.")
        return item

    @app.delete("/api/history/{analysis_id}", status_code=204)
    def history_delete(analysis_id: int) -> None:
        if not app.state.history.delete(analysis_id):
            raise HTTPException(404, "Analiz bulunamadı.")

    @app.get("/api/model")
    def model_info() -> dict:
        path = directory / config.METRICS_FILE
        if not path.exists():
            raise HTTPException(404, "Model metrikleri bulunamadı.")
        return json.loads(path.read_text(encoding="utf-8"))

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "model_loaded": app.state.detector is not None, "version": __version__}

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app
