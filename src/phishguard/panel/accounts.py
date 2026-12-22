"""Signing in to the panel, what each role may do, and managing users.

A sign-in can take several steps: the password, the code of the authenticator app, an own password
instead of the one an administrator handed out, and the setup of the app. Until all are done, the
session opens nothing but the next step.
"""

import re
from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from . import security, two_step
from .drill_store import DrillStore
from .store import ROLES, SESSION_HOURS, SIGN_IN_MINUTES, LastAdmin, Store, _iso, _now

COOKIE = "phishguard_panel"
_LOCAL = {"localhost", "127.0.0.1"}
_NAME = re.compile(r"[a-z0-9çğıöşü][a-z0-9çğıöşü._@+-]{1,99}")
_EXPIRED = "Oturum açmanız gerekiyor."

Password = Annotated[str, Field(max_length=1_000)]
NewPassword = Annotated[str, Field(min_length=security.MIN_PASSWORD, max_length=1_000)]
Code = Annotated[str, Field(max_length=20)]
Name = Annotated[str, Field(max_length=100)]
Role = Literal[ROLES]


class SignIn(BaseModel):
    name: Name
    password: Password


class CodeOnly(BaseModel):
    code: Code


class FirstPassword(BaseModel):
    new: NewPassword


class PasswordChange(BaseModel):
    current: Password
    new: NewPassword


class TwoStepStart(BaseModel):
    """Needed to move to another phone, not during the sign-in, which has just asked for them."""

    password: Password = ""
    code: Code = ""


class NewUser(BaseModel):
    name: Name
    role: Role
    drills: bool = False


class UserChange(BaseModel):
    name: Name
    role: Role
    drills: bool


class UserName(BaseModel):
    name: Name


def cookie_name(request: Request) -> str:
    # With this prefix, a browser takes the cookie from the panel only, not from a neighbouring subdomain.
    return COOKIE if request.url.hostname in _LOCAL else f"__Host-{COOKIE}"


def _token(request: Request) -> str:
    return request.cookies.get(cookie_name(request), "")


class Access:
    def __init__(self, store: Store, drill_store: DrillStore, one_step_users: frozenset[str]) -> None:
        self.store = store
        self.drill_store = drill_store
        self.one_step_users = one_step_users
        self.passwords = security.RateLimiter()
        # Apart from the others: only names of real users get in here, so nobody can push entries out.
        self.codes = security.RateLimiter()
        # Checked when the name is unknown, so that both cases take equally long.
        self.no_user = security.hash_password(security.new_token())

    def missing_step(self, session: dict) -> str | None:
        """What is left before the session counts as signed in."""
        if session["totp"] and not session["verified"]:
            return "code"
        if session["temporary_until"]:
            return "password"
        if not session["totp"] and session["name"] not in self.one_step_users:
            return "setup"
        return None

    def session(self, request: Request) -> dict:
        """The session, finished or not."""
        session = self.store.session(_token(request))
        if session is None:
            raise HTTPException(401, _EXPIRED)
        return session

    def complete(self, request: Request) -> dict:
        session = self.session(request)
        if self.missing_step(session):
            raise HTTPException(401, _EXPIRED)
        return session

    def give_session(self, request: Request, response: Response, name: str, verified: bool) -> dict:
        """Start a new session in place of the current one and tell what is left to do."""
        user = self.store.user(name)
        if user is None:  # removed in this very moment
            raise HTTPException(401, _EXPIRED)
        step = self.missing_step(user | {"verified": verified})
        self.store.end_session(_token(request))
        response.set_cookie(
            cookie_name(request),
            self.store.start_session(name, verified, complete=step is None),
            max_age=SIGN_IN_MINUTES * 60 if step else SESSION_HOURS * 3600,
            httponly=True,
            samesite="strict",
            secure=request.url.hostname not in _LOCAL,
        )
        return {"step": step}

    def check_password(self, address: str, name: str, password: str) -> dict:
        limits = [
            (f"login:{address}:{name}", 10, 900),
            (f"login-ip:{address}", 50, 900),
            (f"login-name:{name}", 100, 900),
        ]
        _wait(self.passwords.take(limits))
        user = self.store.user(name)
        stored = user["password"] if user else self.no_user
        if not security.check_password(password, stored) or user is None:
            raise HTTPException(403, "Kullanıcı adı veya parola yanlış.")
        self.passwords.give_back(limits)
        self.passwords.clear(limits[0][0])
        return user

    def check_code(self, name: str, code: str) -> None:
        # A code is only six digits, so guessing has to stay hopeless over many days too.
        limits = [(name, 10, 900), (f"{name}\nday", 30, 86_400)]
        _wait(self.codes.take(limits))
        if not self.store.use_code(name, code):
            self.store.note(name, "wrong_code")
            raise HTTPException(403, "Kod yanlış ya da daha önce kullanıldı. Uygulamadaki yeni kodu yazın.")
        self.codes.give_back(limits)

    def forgive_codes(self, name: str) -> None:
        self.codes.clear(name)
        self.codes.clear(f"{name}\nday")

    def new_password(self, name: str, old: str | None, new: str) -> None:
        problem = security.weakness(new, name)
        if old is not None and new == old:
            problem = "Yeni parola eskisinden farklı olmalı."
        if problem:
            raise HTTPException(422, problem)
        self.store.set_password(name, new)
        self.store.note(name, "password_changed")


def signed_in(request: Request) -> str:
    return request.app.state.access.complete(request)["name"]


def _at_least(role: str) -> Callable[[Request], str]:
    def check(request: Request) -> str:
        session = request.app.state.access.complete(request)
        if ROLES.index(session["role"]) < ROLES.index(role):
            raise HTTPException(403, "Bu işlem için yetkiniz yok.")
        return session["name"]

    return check


User = Annotated[str, Depends(signed_in)]
Analyst = Annotated[str, Depends(_at_least("analyst"))]
Admin = Annotated[str, Depends(_at_least("admin"))]


def _wait(seconds: int) -> None:
    if seconds:
        minutes = -(-seconds // 60)
        raise HTTPException(
            429, f"Çok fazla deneme. {minutes} dakika sonra yeniden deneyin.", {"Retry-After": str(seconds)}
        )


def sign_in_routes(access: Access, client: Callable[[Request], str]) -> APIRouter:
    router = APIRouter(prefix="/api/panel")
    store = access.store
    Session = Annotated[dict, Depends(access.session)]

    def expect(session: dict, step: str) -> None:
        if access.missing_step(session) != step:
            raise HTTPException(409, "Bu adım şu anda gerekli değil. Sayfayı yenileyin.")

    @router.post("/login")
    def login(body: SignIn, request: Request, response: Response) -> dict:
        name = body.name.strip().lower()
        user = access.check_password(client(request), name, body.password)
        if user["temporary_until"] and user["temporary_until"] <= _iso(_now()):
            raise HTTPException(403, "Geçici parolanın süresi doldu. Yöneticinizden yenisini isteyin.")
        return access.give_session(request, response, name, verified=False)

    @router.post("/login/code")
    def login_code(body: CodeOnly, session: Session, request: Request, response: Response) -> dict:
        expect(session, "code")
        access.check_code(session["name"], body.code)
        return access.give_session(request, response, session["name"], verified=True)

    @router.post("/login/password")
    def login_password(body: FirstPassword, session: Session, request: Request, response: Response) -> dict:
        expect(session, "password")
        if security.check_password(body.new, session["password"]):
            raise HTTPException(422, "Yeni parola geçici paroladan farklı olmalı.")
        access.new_password(session["name"], None, body.new)
        return access.give_session(request, response, session["name"], bool(session["verified"]))

    @router.post("/logout", status_code=204)
    def logout(request: Request, response: Response) -> None:
        store.end_session(_token(request))
        response.delete_cookie(
            cookie_name(request),
            httponly=True,
            samesite="strict",
            secure=request.url.hostname not in _LOCAL,
        )

    @router.get("/me")
    def me(user: User, session: Session) -> dict:
        return {
            "user": user,
            "role": session["role"],
            "drills": access.drill_store.is_manager(user),
            "two_step": bool(session["totp"]),
        }

    @router.post("/password", status_code=204)
    def change_password(body: PasswordChange, user: User, request: Request, response: Response) -> None:
        verified = bool(access.session(request)["verified"])
        access.check_password(client(request), user, body.current)
        access.new_password(user, body.current, body.new)
        access.give_session(request, response, user, verified)

    # The secret waits in the session until a code proves that the app has it.
    @router.post("/two-step/start")
    def two_step_start(body: TwoStepStart, session: Session, request: Request) -> dict:
        name, step = session["name"], access.missing_step(session)
        if step is None:  # a stolen session must not be enough to take over the account
            access.check_password(client(request), name, body.password)
            if session["totp"]:
                access.check_code(name, body.code)
        else:
            expect(session, "setup")
        secret = two_step.new_secret()
        store.offer_two_step(_token(request), secret)
        return {"secret": secret, "qr": two_step.qr_rows(secret, name)}

    @router.post("/two-step/confirm")
    def two_step_confirm(body: CodeOnly, session: Session, request: Request, response: Response) -> dict:
        name, secret = session["name"], session["new_totp"]
        if access.missing_step(session) not in (None, "setup") or secret is None:
            raise HTTPException(409, "Kurulum baştan başlatılmalı. Sayfayı yenileyin.")
        used = two_step.matching_step(secret, body.code)
        if used is None:
            raise HTTPException(
                403, "Kod yanlış. Uygulamadaki yeni kodu yazın ve telefonunuzun saatini kontrol edin."
            )
        store.set_two_step(name, secret, used)
        store.note(name, "two_step_set")
        return access.give_session(request, response, name, verified=True)

    return router


def user_routes(access: Access) -> APIRouter:
    router = APIRouter(prefix="/api/panel/users")
    store, drill_store = access.store, access.drill_store

    def somebody_else(name: str, user: str) -> None:
        if name == user:
            raise HTTPException(409, "Bunu kendi hesabınız için yapamazsınız. Başka bir yönetici yapabilir.")
        if store.user(name) is None:
            raise HTTPException(404, "Kullanıcı bulunamadı.")

    def set_drills(user: str, name: str, allowed: bool) -> None:
        if allowed != (name in drill_store.managers()):
            drill_store.set_manager(name, allowed)
            store.note(user, "drills_on" if allowed else "drills_off", name)

    @router.get("")
    def users(user: Admin) -> dict:
        managers = drill_store.managers()
        return {
            "items": [u | {"drills": u["name"] in managers} for u in store.users()],
            "log": store.log(),
        }

    @router.post("", status_code=201)
    def add(body: NewUser, user: Admin) -> dict:
        name = body.name.strip().lower()
        if not _NAME.fullmatch(name):
            raise HTTPException(
                422, "Kullanıcı adı en az 2 karakter olmalı, harf, rakam ve . _ - + @ içerebilir."
            )
        if body.drills and body.role == "viewer":
            raise HTTPException(422, "Görüntüleyen tatbikat yapamaz.")
        password = security.temporary_password()
        if not store.add_user(name, password, body.role, temporary=True):
            raise HTTPException(409, "Bu kullanıcı adı zaten var.")
        store.note(user, "user_added", f"{name}, {body.role}")
        set_drills(user, name, body.drills)
        return {"name": name, "password": password}

    @router.post("/change", status_code=204)
    def change(body: UserChange, user: Admin) -> None:
        before = store.user(body.name)
        if before is None:
            raise HTTPException(404, "Kullanıcı bulunamadı.")
        if before["role"] != body.role:
            somebody_else(body.name, user)
            try:
                store.set_role(body.name, body.role)
            except LastAdmin:
                raise HTTPException(409, "En az bir yönetici kalmalı.") from None
            store.note(user, "role_changed", f"{body.name}, {body.role}")
        set_drills(user, body.name, body.drills and body.role != "viewer")

    @router.post("/password")
    def reset_password(body: UserName, user: Admin) -> dict:
        somebody_else(body.name, user)
        password = security.temporary_password()
        store.set_password(body.name, password, temporary=True)
        access.forgive_codes(body.name)
        store.note(user, "password_reset", body.name)
        return {"name": body.name, "password": password}

    @router.post("/two-step", status_code=204)
    def reset_two_step(body: UserName, user: Admin) -> None:
        somebody_else(body.name, user)
        store.set_two_step(body.name, None)
        access.forgive_codes(body.name)
        store.note(user, "two_step_reset", body.name)

    @router.post("/remove", status_code=204)
    def remove(body: UserName, user: Admin) -> None:
        somebody_else(body.name, user)
        try:
            store.remove_user(body.name)
        except LastAdmin:
            raise HTTPException(409, "En az bir yönetici kalmalı.") from None
        store.note(user, "user_removed", body.name)

    return router
