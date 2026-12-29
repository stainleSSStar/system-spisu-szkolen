#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prototyp aplikacji „Karta Szkoleń" — Python 3 (biblioteka standardowa) + SQLite.

Uruchomienie:
    python3 app.py            # http://<adres-komputera> (port 80)
    PORT=4000 python3 app.py  # inny port
"""

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import sys
import traceback
import urllib.parse
from datetime import datetime, timedelta
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import widoki as W

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("KARTA_DB", BASE_DIR / "karta-szkolen.db"))
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "80"))
SESSION_COOKIE = "karta_sid"
SESSION_DAYS = 7
PBKDF2_ROUNDS = 200_000
MAX_BODY = 64 * 1024
MIN_PASSWORD = 6

SEED_USERS = [
    ("admin", "Administrator Systemu", "admin123", "admin"),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  login         TEXT NOT NULL UNIQUE,
  display_name  TEXT NOT NULL,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('user','admin')),
  active        INTEGER NOT NULL DEFAULT 1,
  hide_karta    INTEGER NOT NULL DEFAULT 0,
  lp_seq        INTEGER NOT NULL DEFAULT 1,
  created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  token      TEXT PRIMARY KEY,
  user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  csrf       TEXT NOT NULL,
  expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trainings (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  lp         INTEGER NOT NULL,
  date       TEXT NOT NULL,
  topic      TEXT NOT NULL,
  remarks    TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evaluations (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  training_id INTEGER NOT NULL UNIQUE REFERENCES trainings(id) ON DELETE CASCADE,
  topic       TEXT NOT NULL,
  date        TEXT NOT NULL,
  c1          INTEGER NOT NULL,
  c2          INTEGER NOT NULL,
  c3          INTEGER NOT NULL,
  c4          INTEGER NOT NULL,
  total       INTEGER NOT NULL,
  signature   TEXT NOT NULL DEFAULT '',
  created_at  TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);
"""

OK_MSG = {
    "zapisano": "Rekord został zapisany. Teraz kliknij „OCENA” przy tym wierszu, aby wypełnić ocenę.",
    "dodano": "Szkolenie zostało dodane do karty wybranego użytkownika.",
    "ocena": "Ocena została zapisana. Możesz teraz wydrukować dokument.",
    "haslo": "Hasło zostało zmienione.",
    "konto": "Konto zostało utworzone.",
    "zmieniono": "Zmiany zostały zapisane.",
    "usunięto": "Rekord został usunięty.",
}


# --------------------------------------------------------------------------- #
#  pomocnicze
# --------------------------------------------------------------------------- #
def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def connect():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def hash_password(password):
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt.hex()}${dk.hex()}"


def verify_password(password, stored):
    try:
        algo, rounds, salt_hex, dk_hex = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 bytes.fromhex(salt_hex), int(rounds))
        return hmac.compare_digest(dk.hex(), dk_hex)
    except (ValueError, AttributeError):
        return False


def norm_date(text):
    """Przyjmuje DD.MM.RRRR, RRRR-MM-DD, DD-MM-RRRR, DD/MM/RRRR → zwraca DD.MM.RRRR."""
    text = (text or "").strip()
    if not text:
        return None
    for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).strftime("%d.%m.%Y")
        except ValueError:
            continue
    return None


def is_admin(user):
    return user is not None and user["role"] == "admin"


def home_url(user):
    if is_admin(user):
        return "/admin/uzytkownicy"
    if user["hide_karta"]:
        return "/"
    return "/karta"


def safe_return_path(value, default):
    """Zwraca tylko lokalne ścieżki powrotu do karty lub listy szkoleń."""
    value = (value or "").strip()
    if not value:
        return default
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme or parsed.netloc or not value.startswith("/"):
        return default
    if parsed.path in ("/karta", "/admin/szkolenia"):
        return value
    return default


# --------------------------------------------------------------------------- #
#  wyjątki sterujące
# --------------------------------------------------------------------------- #
class HttpError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


class Redirect(Exception):
    def __init__(self, location):
        super().__init__(location)
        self.location = location


def prg(path, ok=None, err=None):
    params = {}
    if ok:
        params["ok"] = ok
    if err:
        params["err"] = err
    separator = "&" if "?" in path else "?"
    url = path + (separator + urllib.parse.urlencode(params) if params else "")
    raise Redirect(url)


class Ctx:
    def __init__(self, db, user, csrf, path, query, form):
        self.db = db
        self.user = user
        self.csrf = csrf
        self.path = path
        self.query = query
        self.form = form
        self.cookies = []

    def add_cookie(self, name, value, max_age):
        self.cookies.append(
            f"{name}={value}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Lax")

    def flash(self):
        ok = self.query.get("ok", [""])[0]
        err = self.query.get("err", [""])[0]
        if err:
            return ("err", err)
        if ok in OK_MSG:
            return ("ok", OK_MSG[ok])
        return None

    def q(self, name, default=""):
        return self.query.get(name, [default])[0]


def require_user(ctx):
    if ctx.user is None:
        raise Redirect("/login")


def require_admin(ctx):
    require_user(ctx)
    if not is_admin(ctx.user):
        raise HttpError(403, "Ta strona jest dostępna tylko dla administratora.")


def require_karta_access(ctx):
    require_user(ctx)
    if ctx.user["hide_karta"]:
        raise HttpError(403, "Twoje konto nie ma dostępu do karty szkoleń.")


def load_training(db, training_id):
    return db.execute(
        """SELECT t.*, u.login, u.display_name
             FROM trainings t JOIN users u ON u.id = t.user_id
            WHERE t.id = ?""", (training_id,)).fetchone()


def require_training_access(ctx, training_id):
    tr = load_training(ctx.db, training_id)
    if tr is None:
        raise HttpError(404, "Nie znaleziono takiego szkolenia.")
    if tr["user_id"] != ctx.user["id"] and not is_admin(ctx.user):
        raise HttpError(403, "Nie masz dostępu do tego szkolenia.")
    if tr["user_id"] == ctx.user["id"] and ctx.user["hide_karta"]:
        raise HttpError(403, "Twoje konto nie ma dostępu do karty szkoleń.")
    return tr


def karta_rows(db, user_id):
    return db.execute(
        """SELECT t.*, e.total AS eval_total
             FROM trainings t
             LEFT JOIN evaluations e ON e.training_id = t.id
            WHERE t.user_id = ?
            ORDER BY t.lp, t.id""", (user_id,)).fetchall()


def next_lp(db, user_id):
    """Następny numer Lp. użytkownika (trwały licznik — numery się nie powtarzają)."""
    row = db.execute("SELECT lp_seq FROM users WHERE id = ?", (user_id,)).fetchone()
    return row[0] if row else 1


def take_lp(db, user_id):
    """Atomowo pobiera numer Lp. i od razu zwiększa licznik.

    Zapis zaczyna się od UPDATE, więc SQLite blokuje bazę dla innych zapisujących
    już w tym miejscu — dwie osoby zapisujące w tej samej chwili dostają różne numery.
    """
    cur = db.execute("UPDATE users SET lp_seq = lp_seq + 1 WHERE id = ?", (user_id,))
    if cur.rowcount == 0:
        return 1
    row = db.execute("SELECT lp_seq - 1 FROM users WHERE id = ?", (user_id,)).fetchone()
    return row[0]


def active_admins(db):
    return db.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'admin' AND active = 1").fetchone()[0]


# --------------------------------------------------------------------------- #
#  routing
# --------------------------------------------------------------------------- #
ROUTES = []


def route(method, pattern):
    def decorator(fn):
        ROUTES.append((method, re.compile(pattern), fn))
        return fn
    return decorator


@route("GET", r"/")
def home(ctx):
    require_user(ctx)
    if not is_admin(ctx.user) and ctx.user["hide_karta"]:
        return W.no_karta_page(ctx.user, ctx.csrf)
    raise Redirect(home_url(ctx.user))


@route("GET", r"/login")
def login_form(ctx):
    if ctx.user is not None:
        raise Redirect(home_url(ctx.user))
    return W.login_page()


@route("POST", r"/login")
def login(ctx):
    login_ = ctx.form.get("login", "").strip()
    haslo = ctx.form.get("haslo", "")
    row = ctx.db.execute(
        "SELECT * FROM users WHERE LOWER(login) = LOWER(?)", (login_,)).fetchone()
    if row is None or not verify_password(haslo, row["password_hash"]):
        return W.login_page(error="Nieprawidłowy login lub hasło.")
    if not row["active"]:
        return W.login_page(error="Konto jest nieaktywne. Skontaktuj się z administratorem.")
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(24)
    expires = (datetime.now() + timedelta(days=SESSION_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    ctx.db.execute("DELETE FROM sessions WHERE expires_at <= ?", (now_str(),))
    ctx.db.execute(
        "INSERT INTO sessions(token, user_id, csrf, expires_at) VALUES (?,?,?,?)",
        (token, row["id"], csrf, expires))
    ctx.db.commit()
    ctx.add_cookie(SESSION_COOKIE, token, SESSION_DAYS * 86400)
    raise Redirect(home_url(row))


@route("POST", r"/wyloguj")
def logout(ctx):
    require_user(ctx)
    ctx.db.execute("DELETE FROM sessions WHERE token = ?", (ctx.session_token,))
    ctx.db.commit()
    ctx.add_cookie(SESSION_COOKIE, "", 0)
    raise Redirect("/login")


# ---- Karta Szkoleń --------------------------------------------------------- #
@route("GET", r"/karta")
def karta(ctx):
    require_karta_access(ctx)
    rows = karta_rows(ctx.db, ctx.user["id"])
    return W.karta_page(ctx.user, rows, next_lp(ctx.db, ctx.user["id"]),
                        ctx.csrf, ctx.flash())


@route("POST", r"/karta/dodaj")
def karta_dodaj(ctx):
    require_karta_access(ctx)
    date = norm_date(ctx.form.get("data", ""))
    topic = ctx.form.get("temat", "").strip()
    remarks = ctx.form.get("uwagi", "").strip()
    if date is None:
        prg("/karta", err="Podaj datę szkolenia (DD.MM.RRRR) albo wybierz ją z kalendarza.")
    if not topic:
        prg("/karta", err="Podaj temat szkolenia.")
    lp = take_lp(ctx.db, ctx.user["id"])
    ctx.db.execute(
        """INSERT INTO trainings(user_id, lp, date, topic, remarks, created_at)
           VALUES (?,?,?,?,?,?)""",
        (ctx.user["id"], lp, date, topic, remarks, now_str()))
    ctx.db.commit()
    prg("/karta", ok="zapisano")


@route("GET", r"/druk/karta")
def druk_karta(ctx):
    require_user(ctx)
    target = ctx.user
    konto = ctx.q("konto")
    if konto:
        if not is_admin(ctx.user):
            raise HttpError(403, "Nie masz dostępu do kart innych użytkowników.")
        try:
            uid = int(konto)
        except ValueError:
            raise HttpError(404, "Nie znaleziono takiego konta.")
        target = ctx.db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        if target is None:
            raise HttpError(404, "Nie znaleziono takiego konta.")
    else:
        require_karta_access(ctx)
    rows = karta_rows(ctx.db, target["id"])
    default_back = "/admin/szkolenia" if konto else "/karta"
    back_url = safe_return_path(ctx.q("powrot"), default_back)
    return W.karta_print(target, rows, ctx.csrf, back_url=back_url)


# ---- Ocena ----------------------------------------------------------------- #
@route("GET", r"/ocena/(\d+)")
def ocena_form(ctx, tid):
    require_user(ctx)
    tr = require_training_access(ctx, int(tid))
    ev = ctx.db.execute("SELECT * FROM evaluations WHERE training_id = ?",
                        (tr["id"],)).fetchone()
    locked = ev is not None and not is_admin(ctx.user)
    back_url = safe_return_path(ctx.q("powrot"), "/karta")
    return W.ocena_page(ctx.user, tr, ev, ctx.csrf, locked, ctx.flash(), back_url=back_url)


@route("POST", r"/ocena/(\d+)")
def ocena_save(ctx, tid):
    require_user(ctx)
    tr = require_training_access(ctx, int(tid))
    ev = ctx.db.execute("SELECT * FROM evaluations WHERE training_id = ?",
                        (tr["id"],)).fetchone()
    if ev is not None and not is_admin(ctx.user):
        raise HttpError(403, "Ocena została już zapisana — nie można jej zmienić.")
    back_url = safe_return_path(ctx.form.get("powrot"), "/karta")

    def fail(msg):
        return W.ocena_page(ctx.user, tr, ev, ctx.csrf, False, ("err", msg), ctx.form,
                            back_url=back_url)

    points = []
    for i in range(1, 5):
        raw = ctx.form.get(f"c{i}", "").strip()
        if not raw.isdigit() or not 1 <= int(raw) <= 5:
            return fail(f'Zaznacz ocenę 1–5 w kryterium nr {i}.')
        points.append(int(raw))

    topic = ctx.form.get("temat", "").strip() or tr["topic"]
    date_raw = ctx.form.get("data", "").strip()
    date = norm_date(date_raw) if date_raw else tr["date"]
    if date is None:
        return fail("Data szkolenia musi być w formacie DD.MM.RRRR.")
    signature = ctx.form.get("podpis", "").strip()
    total = sum(points)
    now = now_str()
    ctx.db.execute(
        """INSERT INTO evaluations(training_id, topic, date, c1, c2, c3, c4, total,
                                   signature, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(training_id) DO UPDATE SET
             topic = excluded.topic, date = excluded.date,
             c1 = excluded.c1, c2 = excluded.c2, c3 = excluded.c3, c4 = excluded.c4,
             total = excluded.total, signature = excluded.signature,
             updated_at = excluded.updated_at""",
        (tr["id"], topic, date, *points, total, signature, now, now))
    ctx.db.commit()
    powrot = urllib.parse.urlencode({"powrot": back_url})
    prg(f"/ocena/{tr['id']}?{powrot}", ok="ocena")


@route("GET", r"/druk/ocena/(\d+)")
def druk_ocena(ctx, tid):
    require_user(ctx)
    tr = require_training_access(ctx, int(tid))
    ev = ctx.db.execute("SELECT * FROM evaluations WHERE training_id = ?",
                        (tr["id"],)).fetchone()
    if ev is None:
        raise HttpError(404, "Ocena dla tego szkolenia nie została jeszcze zapisana.")
    back_url = safe_return_path(ctx.q("powrot"), "/karta")
    return W.ocena_print(ctx.user, tr, ev, ctx.csrf, back_url=back_url)


# ---- własne hasło ---------------------------------------------------------- #
@route("GET", r"/haslo")
def haslo_form(ctx):
    require_user(ctx)
    return W.password_page(ctx.user, ctx.csrf, ctx.flash())


@route("POST", r"/haslo")
def haslo_save(ctx):
    require_user(ctx)
    stare = ctx.form.get("stare", "")
    nowe = ctx.form.get("nowe", "")
    powtorz = ctx.form.get("powtorz", "")
    if not verify_password(stare, ctx.user["password_hash"]):
        return W.password_page(ctx.user, ctx.csrf, ("err", "Obecne hasło jest nieprawidłowe."))
    if len(nowe) < MIN_PASSWORD:
        return W.password_page(ctx.user, ctx.csrf,
                               ("err", f"Nowe hasło musi mieć co najmniej {MIN_PASSWORD} znaków."))
    if nowe != powtorz:
        return W.password_page(ctx.user, ctx.csrf, ("err", "Nowe hasła nie są identyczne."))
    ctx.db.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                   (hash_password(nowe), ctx.user["id"]))
    ctx.db.commit()
    prg("/haslo", ok="haslo")


# ---- panel: użytkownicy --------------------------------------------------- #
@route("GET", r"/admin/uzytkownicy")
def admin_users(ctx):
    require_admin(ctx)
    users = ctx.db.execute(
        """SELECT u.*, (SELECT COUNT(*) FROM trainings t WHERE t.user_id = u.id) AS ile
             FROM users u ORDER BY u.id""").fetchall()
    return W.users_page(ctx.user, users, ctx.csrf, ctx.flash())


@route("POST", r"/admin/uzytkownicy/nowy")
def admin_user_create(ctx):
    require_admin(ctx)
    login_ = ctx.form.get("login", "").strip()
    nazwa = ctx.form.get("nazwa", "").strip()
    haslo = ctx.form.get("haslo", "")
    rola = ctx.form.get("rola", "user")
    if not login_ or not nazwa:
        prg("/admin/uzytkownicy", err="Login i nazwa wyświetlana są wymagane.")
    if rola not in ("user", "admin"):
        prg("/admin/uzytkownicy", err="Nieprawidłowa rola.")
    if len(haslo) < MIN_PASSWORD:
        prg("/admin/uzytkownicy", err=f"Hasło musi mieć co najmniej {MIN_PASSWORD} znaków.")
    exists = ctx.db.execute("SELECT 1 FROM users WHERE LOWER(login) = LOWER(?)",
                            (login_,)).fetchone()
    if exists:
        prg("/admin/uzytkownicy", err=f"Login „{login_}” jest już zajęty.")
    ctx.db.execute(
        """INSERT INTO users(login, display_name, password_hash, role, active, created_at)
           VALUES (?,?,?,?,1,?)""",
        (login_, nazwa, hash_password(haslo), rola, now_str()))
    ctx.db.commit()
    prg("/admin/uzytkownicy", ok="konto")


@route("GET", r"/admin/uzytkownicy/(\d+)/edycja")
def admin_user_edit_form(ctx, uid):
    require_admin(ctx)
    target = ctx.db.execute("SELECT * FROM users WHERE id = ?", (int(uid),)).fetchone()
    if target is None:
        raise HttpError(404, "Nie znaleziono takiego konta.")
    return W.user_edit_page(ctx.user, target, ctx.csrf, ctx.flash())


@route("POST", r"/admin/uzytkownicy/(\d+)/edycja")
def admin_user_edit_save(ctx, uid):
    require_admin(ctx)
    target = ctx.db.execute("SELECT * FROM users WHERE id = ?", (int(uid),)).fetchone()
    if target is None:
        raise HttpError(404, "Nie znaleziono takiego konta.")
    same = target["id"] == ctx.user["id"]
    login_ = ctx.form.get("login", "").strip()
    nazwa = ctx.form.get("nazwa", "").strip()
    haslo = ctx.form.get("haslo", "")
    if not login_ or not nazwa:
        return W.user_edit_page(ctx.user, target, ctx.csrf,
                                ("err", "Login i nazwa wyświetlana są wymagane."))
    clash = ctx.db.execute("SELECT 1 FROM users WHERE LOWER(login) = LOWER(?) AND id != ?",
                           (login_, target["id"])).fetchone()
    if clash:
        return W.user_edit_page(ctx.user, target, ctx.csrf,
                                ("err", f"Login „{login_}” jest już zajęty."))
    rola = target["role"]
    aktywne = target["active"]
    hide_karta = target["hide_karta"]
    if not same:
        rola = ctx.form.get("rola", rola)
        if rola not in ("user", "admin"):
            rola = target["role"]
        aktywne = 1 if ctx.form.get("aktywne", "1") == "1" else 0
        hide_karta = 1 if ctx.form.get("hide_karta") == "1" else 0
        if target["role"] == "admin" and target["active"] and (rola != "admin" or not aktywne):
            if active_admins(ctx.db) <= 1:
                return W.user_edit_page(
                    ctx.user, target, ctx.csrf,
                    ("err", "To jedyne aktywne konto administratora — nie można go zdegradować "
                            "ani dezaktywować."))
    if haslo and len(haslo) < MIN_PASSWORD:
        return W.user_edit_page(ctx.user, target, ctx.csrf,
                                ("err", f"Hasło musi mieć co najmniej {MIN_PASSWORD} znaków."))
    ctx.db.execute(
        "UPDATE users SET login = ?, display_name = ?, role = ?, active = ?, hide_karta = ? WHERE id = ?",
        (login_, nazwa, rola, aktywne, hide_karta, target["id"]))
    if haslo:
        ctx.db.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                       (hash_password(haslo), target["id"]))
    if not aktywne:
        ctx.db.execute("DELETE FROM sessions WHERE user_id = ?", (target["id"],))
    ctx.db.commit()
    prg("/admin/uzytkownicy", ok="zmieniono")


@route("POST", r"/admin/uzytkownicy/(\d+)/usun")
def admin_user_delete(ctx, uid):
    require_admin(ctx)
    target = ctx.db.execute("SELECT * FROM users WHERE id = ?", (int(uid),)).fetchone()
    if target is None:
        raise HttpError(404, "Nie znaleziono takiego konta.")
    if target["id"] == ctx.user["id"]:
        prg("/admin/uzytkownicy", err="Nie możesz usunąć własnego konta.")
    if target["role"] == "admin" and target["active"] and active_admins(ctx.db) <= 1:
        prg("/admin/uzytkownicy",
            err="To jedyne aktywne konto administratora — nie można go usunąć.")
    ctx.db.execute("DELETE FROM users WHERE id = ?", (target["id"],))
    ctx.db.commit()
    prg("/admin/uzytkownicy", ok="usunięto")


# ---- panel: szkolenia ----------------------------------------------------- #
@route("GET", r"/admin/szkolenia")
def admin_trainings(ctx):
    require_admin(ctx)
    f_konto = ctx.q("konto").strip()
    f_nazwa = ctx.q("nazwa").strip()
    f_uzytkownicy = []
    for raw in ctx.query.get("uzytkownicy", []):
        if raw.isdigit():
            uid = int(raw)
            if uid not in f_uzytkownicy:
                f_uzytkownicy.append(uid)
    rows = ctx.db.execute(
        """SELECT t.*, u.login, u.display_name, e.total AS eval_total
             FROM trainings t
             JOIN users u ON u.id = t.user_id
             LEFT JOIN evaluations e ON e.training_id = t.id
            ORDER BY u.display_name, t.lp, t.id""").fetchall()
    if f_konto:
        rows = [r for r in rows if f_konto.casefold() in r["login"].casefold()]
    if f_nazwa:
        rows = [r for r in rows if f_nazwa.casefold() in r["display_name"].casefold()]
    if f_uzytkownicy:
        rows = [r for r in rows if r["user_id"] in f_uzytkownicy]
    users = ctx.db.execute(
        "SELECT id, login, display_name, active, role FROM users ORDER BY display_name").fetchall()
    return W.trainings_page(ctx.user, rows,
                            {"konto": f_konto, "nazwa": f_nazwa,
                             "uzytkownicy": f_uzytkownicy},
                            ctx.csrf, ctx.flash(), users, ctx.q("dodaj") or None)


@route("POST", r"/admin/szkolenia/nowe")
def admin_training_create(ctx):
    require_admin(ctx)
    raw_uid = ctx.form.get("user_id", "").strip()
    if not raw_uid.isdigit():
        prg("/admin/szkolenia", err="Wybierz użytkownika z listy.")
    target = ctx.db.execute("SELECT * FROM users WHERE id = ?", (int(raw_uid),)).fetchone()
    if target is None:
        prg("/admin/szkolenia", err="Nie znaleziono takiego użytkownika.")
    date = norm_date(ctx.form.get("data", ""))
    topic = ctx.form.get("temat", "").strip()
    remarks = ctx.form.get("uwagi", "").strip()
    if date is None:
        prg("/admin/szkolenia",
            err="Podaj datę szkolenia (DD.MM.RRRR) albo wybierz ją z kalendarza.")
    if not topic:
        prg("/admin/szkolenia", err="Podaj temat szkolenia.")
    lp = take_lp(ctx.db, target["id"])
    ctx.db.execute(
        """INSERT INTO trainings(user_id, lp, date, topic, remarks, created_at)
           VALUES (?,?,?,?,?,?)""",
        (target["id"], lp, date, topic, remarks, now_str()))
    ctx.db.commit()
    prg("/admin/szkolenia", ok="dodano")


@route("GET", r"/admin/szkolenia/(\d+)/edycja")
def admin_training_edit_form(ctx, tid):
    require_admin(ctx)
    tr = load_training(ctx.db, int(tid))
    if tr is None:
        raise HttpError(404, "Nie znaleziono takiego szkolenia.")
    back_url = safe_return_path(ctx.q("powrot"), "/admin/szkolenia")
    return W.training_edit_page(ctx.user, tr, ctx.csrf, ctx.flash(), back_url=back_url)


@route("POST", r"/admin/szkolenia/(\d+)/edycja")
def admin_training_edit_save(ctx, tid):
    require_admin(ctx)
    tr = load_training(ctx.db, int(tid))
    if tr is None:
        raise HttpError(404, "Nie znaleziono takiego szkolenia.")
    back_url = safe_return_path(ctx.form.get("powrot"), "/admin/szkolenia")
    date = norm_date(ctx.form.get("data", ""))
    topic = ctx.form.get("temat", "").strip()
    remarks = ctx.form.get("uwagi", "").strip()
    if date is None:
        return W.training_edit_page(ctx.user, tr, ctx.csrf,
                                    ("err", "Data musi być w formacie DD.MM.RRRR."),
                                    back_url=back_url)
    if not topic:
        return W.training_edit_page(ctx.user, tr, ctx.csrf,
                                    ("err", "Temat szkolenia jest wymagany."),
                                    back_url=back_url)
    ctx.db.execute("UPDATE trainings SET date = ?, topic = ?, remarks = ? WHERE id = ?",
                   (date, topic, remarks, tr["id"]))
    ctx.db.commit()
    prg(back_url, ok="zmieniono")


@route("POST", r"/admin/szkolenia/(\d+)/usun")
def admin_training_delete(ctx, tid):
    require_admin(ctx)
    tr = load_training(ctx.db, int(tid))
    if tr is None:
        raise HttpError(404, "Nie znaleziono takiego szkolenia.")
    ctx.db.execute("DELETE FROM trainings WHERE id = ?", (tr["id"],))
    ctx.db.commit()
    back = "/karta" if ctx.form.get("powrot") == "karta" else "/admin/szkolenia"
    prg(back, ok="usunięto")


# --------------------------------------------------------------------------- #
#  serwer HTTP
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = "KartaSzkolenPrototyp/0.1"
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (datetime.now().strftime("%H:%M:%S"), fmt % args))

    # -- pomocnicze --------------------------------------------------------- #
    def _read_form(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        if length > MAX_BODY:
            raise HttpError(413, "Zbyt duży formularz.")
        raw = self.rfile.read(length).decode("utf-8", "replace")
        return {k: v[0] for k, v in urllib.parse.parse_qs(raw, keep_blank_values=True).items()}

    def _load_session(self, db):
        raw = self.headers.get("Cookie")
        if not raw:
            return None, None, None
        try:
            jar = SimpleCookie()
            jar.load(raw)
        except Exception:
            return None, None, None
        morsel = jar.get(SESSION_COOKIE)
        if morsel is None:
            return None, None, None
        row = db.execute(
            """SELECT s.token, s.csrf, u.*
                 FROM sessions s JOIN users u ON u.id = s.user_id
                WHERE s.token = ? AND s.expires_at > ? AND u.active = 1""",
            (morsel.value, now_str())).fetchone()
        if row is None:
            return None, None, None
        return row, row["token"], row["csrf"]

    def _send_html(self, body, status=200, cookies=()):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for c in cookies:
            self.send_header("Set-Cookie", c)
        self.end_headers()
        self.wfile.write(data)

    def _send_redirect(self, location, cookies=()):
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        for c in cookies:
            self.send_header("Set-Cookie", c)
        self.end_headers()

    # -- główna obsługa ----------------------------------------------------- #
    def _dispatch(self, method):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = urllib.parse.parse_qs(parsed.query)
        db = None
        ctx = None
        try:
            db = connect()
            user, token, csrf = self._load_session(db)
            ctx = Ctx(db, user, csrf or "", path, query, {})
            ctx.session_token = token
            if method == "POST":
                ctx.form = self._read_form()
                if user is not None and path != "/login":
                    if not hmac.compare_digest(ctx.form.get("csrf", ""), ctx.csrf):
                        raise HttpError(403, "Nieprawidłowy token formularza (CSRF). "
                                             "Odśwież stronę i spróbuj ponownie.")
            for m, rx, fn in ROUTES:
                if m != method:
                    continue
                match = rx.fullmatch(path)
                if match:
                    body = fn(ctx, *match.groups())
                    self._send_html(body, cookies=ctx.cookies)
                    return
            raise HttpError(404, "Nie znaleziono strony.")
        except Redirect as r:
            self._send_redirect(r.location, cookies=ctx.cookies if ctx else ())
        except HttpError as e:
            user = ctx.user if ctx else None
            self._send_html(W.error_page(e.code, e.message, user,
                                         ctx.csrf if ctx else ""), status=e.code)
        except BrokenPipeError:
            pass
        except Exception:
            traceback.print_exc()
            self._send_html(W.error_page(500, "Wystąpił błąd po stronie serwera."),
                            status=500)
        finally:
            if db is not None:
                db.close()


def init_db():
    con = connect()
    con.executescript(SCHEMA)
    cols = {r["name"] for r in con.execute("PRAGMA table_info(users)")}
    if "lp_seq" not in cols:  # migracja starszej bazy
        con.execute("ALTER TABLE users ADD COLUMN lp_seq INTEGER NOT NULL DEFAULT 1")
        con.execute(
            """UPDATE users SET lp_seq = COALESCE(
                 (SELECT MAX(lp) FROM trainings t WHERE t.user_id = users.id), 0) + 1""")
    if "hide_karta" not in cols:  # migracja starszej bazy
        con.execute("ALTER TABLE users ADD COLUMN hide_karta INTEGER NOT NULL DEFAULT 0")
    con.commit()
    if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        for login_, nazwa, haslo, rola in SEED_USERS:
            con.execute(
                """INSERT INTO users(login, display_name, password_hash, role, active, created_at)
                   VALUES (?,?,?,?,1,?)""",
                (login_, nazwa, hash_password(haslo), rola, now_str()))
        con.commit()
    con.close()


class Server(ThreadingHTTPServer):
    """Serwer HTTP z kolejką wystarczającą dla równoległych zapisów."""
    daemon_threads = True
    request_queue_size = 128


def main():
    init_db()
    httpd = Server((HOST, PORT), Handler)
    print(f"Serwer działa: http://{HOST}:{PORT}", flush=True)
    print("Konta startowe (tworzone wyłącznie przy pustej bazie):", flush=True)
    for login_, nazwa, haslo, rola in SEED_USERS:
        print(f"  {login_} / {haslo}  ({nazwa}, {rola})", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
