"""Phishing drills: harmless practice emails from the IT team to the company's own employees.

Limits that are built in: recipients only at domains whose ownership is proven in DNS, at least
MIN_PEOPLE of them so that nobody is singled out, fixed texts with invented senders, no page that asks
for data, and a record of who started what.
"""

import re
import threading
import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from email.utils import parseaddr
from typing import Annotated, Literal, Protocol
from urllib.parse import parse_qs, urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, StringConstraints

from . import drill_mail as mail
from . import drill_templates as texts
from .drill_store import NAME_DAYS, DrillStore

MIN_PEOPLE = 5
MAX_PEOPLE_PER_DAY = 5_000
MAX_TESTS_PER_DAY = 20
PATH = "/b/"
_ADDRESS = re.compile(r"[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*")
_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
_SAFE_LINKS = ".safelinks.protection.outlook.com"


class Server(Protocol):
    def session(self) -> AbstractContextManager: ...


class Drills:
    def __init__(
        self,
        store: DrillStore,
        server: Server | None = None,
        link_base: str | None = None,
        lookup: Callable[[str], list[str]] = mail.txt_records,
        allow_http: bool = False,  # only for the demo and tests on one computer
        pause: float = 0.5,
    ) -> None:
        self.store = store
        self.server = server
        self.link_base = link_base
        self.lookup = lookup
        self.allow_http = allow_http
        self.pause = pause
        self._sending = threading.Lock()

    # Domains

    def check_domain(self, domain: str, user: str) -> bool:
        """Look at DNS now. Raises DnsError when there is no answer."""
        code = next((d["code"] for d in self.store.domains() if d["domain"] == domain), None)
        verified = code is not None and code in self.lookup(f"_phishguard.{domain}")
        self.store.set_verified(domain, verified, user)
        return verified

    def require_domains(self, domains: set[str], user: str) -> None:
        """An old proof is not enough: the domain may have changed hands."""
        for domain in sorted(domains):
            try:
                verified = self.check_domain(domain, user)
            except mail.DnsError:
                raise HTTPException(503, f"DNS yanıt vermedi, {domain} doğrulanamadı.") from None
            if not verified:
                raise HTTPException(422, f"{domain} size ait bir alan adı olarak doğrulanmamış.")

    def links_from(self, request: Request) -> str:
        base = self.link_base or f"{request.url.scheme}://{request.url.netloc}"
        if not base.startswith("https://") and not self.allow_http:
            raise HTTPException(422, "Paneli https adresinden açın, bağlantı o adresle gönderilir.")
        return base

    # Sending

    def send_waiting(self, most: int = 10) -> float:
        """Send some of the waiting emails. Returns the seconds to wait before the next round."""
        if self.server is None or not self._sending.acquire(blocking=False):
            return 5
        try:
            if not self.store.has_waiting():
                return 3
            with self.server.session() as session:
                for _ in range(most):
                    person = self.store.claim()
                    if person is None:
                        break
                    plan = person["plan"]
                    url = plan["link_base"] + PATH + person["token"]
                    message = texts.message(
                        plan["template"], plan["sender_domain"], person["address"], url, str(plan["id"])
                    )
                    try:
                        mail.deliver(session, message)
                    except mail.Refused as error:
                        self.store.finish(person["id"], "waiting" if error.retry else "failed", str(error))
                        if error.retry:
                            self.store.set_problem(f"{error} Yeniden denenecek.")
                            return 60
                        if error.broken:
                            return 5
                        continue
                    except Exception:
                        self.store.finish(person["id"], "failed", "Beklenmeyen hata.")
                        raise
                    self.store.finish(person["id"], "sent")
                    time.sleep(self.pause)
            self.store.set_problem(None)
            return 0
        except mail.MailError as error:
            self.store.set_problem(f"{error} Yeniden denenecek.")
            return 60
        finally:
            self._sending.release()

    # Recognising a reported drill

    def recognise(self, email: dict, note: str) -> tuple[int | None, bool]:
        """Record that a recipient noticed the drill. Returns its number and whether the email is only that.

        The secret in the link shows whose copy it is, so that counts. But an attacker could copy such a
        link into a real attack. Only a mail that matches the drill in everything else, the text included,
        may be kept out of the list of reports.
        """
        urls = [_unwrapped(link["url"]) for link in email["links"]]
        found = {}
        for url in urls:
            token = _path(url).removeprefix(PATH)
            if _TOKEN.fullmatch(token) and (drill := self.store.find(token)):
                if url == drill["link_base"] + PATH + token:
                    found[url] = drill
        if not found:
            return None, False
        for drill in found.values():
            self.store.reported(drill["person"], note)
        template = texts.TEMPLATES[drill["template"]]
        rest = _words(email["body"])
        complete = all(_words(p) in rest for p in template.paragraphs)
        for known in (*template.paragraphs, template.link, template.sender, *found):
            rest = rest.replace(_words(known), " ", 1)
        same = (
            len(found) == 1
            and all(url in found for url in urls)
            and not email["attachments"]
            and parseaddr(email["from"])[1].lower() == texts.address(template, drill["sender_domain"])
            and _words(email["subject"]) == _words(template.subject)
            and complete
            and not any(c.isalnum() for c in rest)
        )
        return drill["drill"], same


def _words(text: str) -> str:
    return " ".join(text.split())


def _path(url: str) -> str:
    try:
        return urlsplit(url).path
    except ValueError:
        return ""


def _unwrapped(url: str) -> str:
    """The address inside an Outlook Safe Links wrapper, or "" when it cannot be read."""
    try:
        parts = urlsplit(url)
        if (parts.hostname or "").endswith(_SAFE_LINKS):
            return parse_qs(parts.query).get("url", [""])[0]
    except ValueError:
        return ""
    return url


class Domain(BaseModel):
    domain: str = Field(min_length=1, max_length=253)


class Mail(BaseModel):
    template: Literal[tuple(texts.TEMPLATES)]
    sender_domain: str = Field(max_length=253)


class TestMail(Mail):
    __test__ = False  # not a test case for pytest
    address: str = Field(max_length=320)


class NewDrill(Mail):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    addresses: list[Annotated[str, StringConstraints(max_length=320)]] = Field(max_length=MAX_PEOPLE_PER_DAY)


def _split(address: str) -> tuple[str, str] | None:
    local, at, domain = address.strip().lower().rpartition("@")
    domain = mail.clean_domain(domain)
    return (local, domain) if at and domain and len(local) <= 64 and _ADDRESS.fullmatch(local) else None


def panel_routes(drills: Drills, signed_in: Callable, limiter) -> APIRouter:
    router = APIRouter(prefix="/api/panel/drills")
    store = drills.store

    def manager(user: Annotated[str, Depends(signed_in)]) -> str:
        if not store.is_manager(user):
            raise HTTPException(403, "Tatbikat yetkiniz yok.")
        return user

    User, Manager = Annotated[str, Depends(signed_in)], Annotated[str, Depends(manager)]

    def existing(number: int) -> dict:
        drill = store.get(number)
        if drill is None:
            raise HTTPException(404, "Tatbikat bulunamadı.")
        return drill

    def ready(user: str, domains: set[str]) -> None:
        if drills.server is None:
            raise HTTPException(409, "Sunucuda posta ayarları yapılmamış.")
        if drills.link_base and not drills.allow_http:
            host = urlsplit(drills.link_base).hostname or ""
            known = [d["domain"] for d in store.domains()]
            owner = next((d for d in known if host == d or host.endswith(f".{d}")), None)
            if owner is None:
                raise HTTPException(422, f"Bağlantı adresi {host} doğrulanmış alan adlarınızda değil.")
            domains = domains | {owner}
        drills.require_domains(domains, user)

    @router.get("")
    def overview(user: User) -> dict:
        allowed = store.is_manager(user)
        return {
            "items": store.list(),
            "manager": allowed,
            "mail": drills.server is not None,
            "domains": store.domains() if allowed else [],
            "log": store.log() if allowed else [],
            "min_people": MIN_PEOPLE,
            "templates": [
                {
                    "id": key,
                    "title": t.title,
                    "sender": t.sender,
                    "mailbox": t.mailbox,
                    "subject": t.subject,
                    "paragraphs": t.paragraphs,
                    "link": t.link,
                }
                for key, t in texts.TEMPLATES.items()
            ],
        }

    @router.post("/domains", status_code=204)
    def add_domain(body: Domain, user: Manager) -> None:
        domain = mail.clean_domain(body.domain.strip().removeprefix("@"))
        if domain is None:
            raise HTTPException(422, "Şirketinize ait bir alan adı yazın, örneğin firma.com.")
        if len(store.domains()) >= 50:
            raise HTTPException(422, "En fazla 50 alan adı eklenebilir.")
        store.add_domain(domain, user)

    @router.post("/domains/check")
    def check_domain(body: Domain, user: Manager) -> dict:
        try:
            return {"verified": drills.check_domain(body.domain, user)}
        except mail.DnsError:
            raise HTTPException(503, "DNS yanıt vermedi. Biraz sonra yeniden deneyin.") from None

    @router.post("/domains/remove", status_code=204)
    def remove_domain(body: Domain, user: Manager) -> None:
        if not store.remove_domain(body.domain, user):
            raise HTTPException(404, "Alan adı bulunamadı.")

    @router.post("/test", status_code=204)
    def send_test(body: TestMail, request: Request, user: Manager) -> None:
        parts = _split(body.address)
        if parts is None:
            raise HTTPException(422, "Adres geçersiz.")
        wait = limiter.retry_after("drill-test", MAX_TESTS_PER_DAY, 86_400)
        if wait:
            raise HTTPException(429, "Bugünkü deneme sınırı doldu.", {"Retry-After": str(wait)})
        ready(user, {parts[1], body.sender_domain})
        address, url = "@".join(parts), f"{drills.links_from(request)}{PATH}test-{body.template}"
        message = texts.message(body.template, body.sender_domain, address, url, "test", test=True)
        limiter.add("drill-test")
        store.note(user, "test_sent", detail=address)
        try:
            with drills.server.session() as session:
                mail.deliver(session, message)
        except (mail.MailError, mail.Refused) as error:
            raise HTTPException(502, str(error)) from None

    @router.post("", status_code=201)
    def start(body: NewDrill, request: Request, user: Manager) -> dict:
        written = [a for a in body.addresses if a.strip()]
        parts = [_split(a) for a in written]
        wrong = [a.strip() for a, p in zip(written, parts, strict=True) if p is None]
        if wrong:
            raise HTTPException(422, f"Geçersiz adres: {', '.join(wrong[:5])}")
        addresses = sorted({"@".join(p) for p in parts})
        if len(addresses) < MIN_PEOPLE:
            raise HTTPException(
                422, f"En az {MIN_PEOPLE} alıcı gerekir. Daha azında toplam sonuç da kişiyi ele verir."
            )
        ready(user, {p[1] for p in parts} | {body.sender_domain})
        if store.people_since(24) + len(addresses) > MAX_PEOPLE_PER_DAY:
            raise HTTPException(429, f"Bir günde en fazla {MAX_PEOPLE_PER_DAY} kişiye gönderilebilir.")
        plan = body.model_dump(include={"name", "template", "sender_domain"})
        return {"id": store.create(plan | {"link_base": drills.links_from(request)}, addresses, user)}

    @router.get("/{number}")
    def details(number: int, user: User) -> dict:
        drill = existing(number)
        title = texts.TEMPLATES[drill["template"]].title
        return drill | {"title": title, "manager": store.is_manager(user), "log": store.log(number)}

    # POST, because looking at results by person leaves a record.
    @router.post("/{number}/people")
    def people(number: int, user: Manager) -> list[dict]:
        existing(number)
        return store.people(number, user)

    @router.post("/{number}/stop", status_code=204)
    def stop(number: int, user: Manager) -> None:
        existing(number)
        store.stop(number, user)

    @router.post("/{number}/forget", status_code=204)
    def forget(number: int, user: Manager) -> None:
        existing(number)
        store.forget_names(number, user)

    return router


def link_routes(drills: Drills) -> APIRouter:
    """The page behind the link. No sign-in: the secret in the address is enough, and it reveals nothing."""
    router = APIRouter()

    @router.get(PATH + "{token}")
    def lesson(token: str) -> HTMLResponse:
        drill = drills.store.find(token) if _TOKEN.fullmatch(token) else None
        key = drill["template"] if drill else token.removeprefix("test-")
        return HTMLResponse(texts.page(key, NAME_DAYS))

    # Mail filters open links too. Only a page that somebody really sees sends this (drill-page.js).
    @router.post(PATH + "{token}", status_code=204)
    def opened(token: str) -> None:
        drill = drills.store.find(token) if _TOKEN.fullmatch(token) else None
        if drill:
            drills.store.clicked(drill["person"])

    return router
