from io import BytesIO

import hmac
import hashlib
import json
import os
import secrets
import re
import smtplib
import ssl
import zipfile
import struct
import zlib
from email.message import EmailMessage
from itsdangerous import URLSafeTimedSerializer, BadData
import sqlite3
import calendar
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse, urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, send_file, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "catvisuals.sqlite3"

app = Flask(__name__)
app.config.update(
    SECRET_KEY=(BASE_DIR / "secret_key").read_text().strip(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
)


def get_database():
    connection = sqlite3.connect(DATABASE, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def create_tables():
    with get_database() as database:
        # CGI starts a new process per request. Only take a write lock for migrations.
        if database.execute("SELECT 1 FROM sqlite_master WHERE type='index' AND name='cv_active_plans_v1'").fetchone():
            return
        database.execute("BEGIN IMMEDIATE")
        database.execute("""
            CREATE TABLE IF NOT EXISTS community_listings (
                id TEXT PRIMARY KEY,
                seller_id INTEGER NOT NULL REFERENCES users(id),
                kind TEXT NOT NULL CHECK (kind IN ('config', 'resourcepack')),
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                price_kopeks INTEGER NOT NULL CHECK (price_kopeks BETWEEN 1 AND 10000000),
                archive BLOB NOT NULL
            )
        """)

        database.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        listing_columns = {row["name"] for row in database.execute("PRAGMA table_info(community_listings)")}
        if "file_format" not in listing_columns:
            database.execute("ALTER TABLE community_listings ADD COLUMN file_format TEXT NOT NULL DEFAULT 'zip'")
        columns = {row["name"] for row in database.execute("PRAGMA table_info(users)")}
        if "session_version" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 0")
        if "banned" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN banned INTEGER NOT NULL DEFAULT 0")
        database.execute("""
            CREATE TABLE IF NOT EXISTS admin_log (
                id INTEGER PRIMARY KEY,
                operation TEXT NOT NULL UNIQUE,
                actor_id INTEGER NOT NULL,
                target_id INTEGER,
                action TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS promo_codes (
                code TEXT PRIMARY KEY,
                amount_kopeks INTEGER NOT NULL,
                activation_limit INTEGER
            )
        """)
        promo_columns = {row["name"] for row in database.execute("PRAGMA table_info(promo_codes)")}
        if "activation_limit" not in promo_columns:
            database.execute("ALTER TABLE promo_codes ADD COLUMN activation_limit INTEGER")
        if "deleted_at" not in promo_columns:
            database.execute("ALTER TABLE promo_codes ADD COLUMN deleted_at TEXT")
        database.execute("""
            INSERT OR IGNORE INTO promo_codes (code, amount_kopeks, activation_limit)
            VALUES ('newcatyear', 15000, NULL)
        """)
        if "email_confirmed" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN email_confirmed INTEGER")
        if "verification_sent_at" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN verification_sent_at TEXT")
        database.execute("""
            CREATE TABLE IF NOT EXISTS friendships (
                low_id INTEGER NOT NULL REFERENCES users(id),
                high_id INTEGER NOT NULL REFERENCES users(id),
                sender_id INTEGER NOT NULL REFERENCES users(id),
                accepted INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (low_id, high_id),
                CHECK (low_id < high_id AND sender_id IN (low_id, high_id))
            )
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS mod_login_attempts (
                id INTEGER PRIMARY KEY,
                ip TEXT NOT NULL,
                email TEXT NOT NULL,
                attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        database.execute("""
            CREATE INDEX IF NOT EXISTS mod_login_ip ON mod_login_attempts(ip)
        """)
        database.execute("""
            CREATE INDEX IF NOT EXISTS mod_login_email ON mod_login_attempts(email)
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                message TEXT NOT NULL,
                destination TEXT NOT NULL,
                read_at TEXT
            )
        """)
        database.execute("""
            CREATE INDEX IF NOT EXISTS notifications_by_user ON notifications(user_id, read_at, id)
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS community_purchases (
                user_id INTEGER NOT NULL REFERENCES users(id),
                product_id TEXT NOT NULL,
                price_kopeks INTEGER NOT NULL,
                PRIMARY KEY (user_id, product_id)
            )
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS cosmetic_purchases (
                user_id INTEGER NOT NULL REFERENCES users(id),
                slug TEXT NOT NULL,
                price_kopeks INTEGER NOT NULL CHECK(price_kopeks > 0),
                purchased_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, slug)
            )
        """)
        if "description" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN description TEXT NOT NULL DEFAULT ''")
        if "balance_kopeks" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN balance_kopeks INTEGER NOT NULL DEFAULT 0")
        if "last_seen" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN last_seen TEXT")
        if "subscription_ends_at" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN subscription_ends_at TEXT")
        if "lifetime_access" not in columns:
            database.execute("ALTER TABLE users ADD COLUMN lifetime_access INTEGER NOT NULL DEFAULT 0")
        database.execute("""
            CREATE TABLE IF NOT EXISTS promo_redemptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                code TEXT NOT NULL,
                amount_kopeks INTEGER NOT NULL,
                redeemed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, code),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS launcher_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT NOT NULL,
                revoked_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS launcher_device_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_code_hash TEXT NOT NULL UNIQUE,
                user_code TEXT NOT NULL UNIQUE,
                created_ip_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT NOT NULL,
                approved_user_id INTEGER,
                approved_at TEXT,
                consumed_at TEXT,
                FOREIGN KEY(approved_user_id) REFERENCES users(id)
            )
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS payment_orders (
                id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                kind TEXT NOT NULL,
                plan_slug TEXT,
                amount_kopeks INTEGER NOT NULL,
                currency TEXT NOT NULL DEFAULT 'RUB',
                provider_bill_id TEXT,
                access_until TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                paid_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        database.execute("""
            CREATE TABLE IF NOT EXISTS profile_avatars (
                user_id INTEGER PRIMARY KEY,
                image BLOB NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        order_columns = {row["name"] for row in database.execute("PRAGMA table_info(payment_orders)")}
        if "access_until" not in order_columns:
            database.execute("ALTER TABLE payment_orders ADD COLUMN access_until TEXT")
        database.execute("""
            CREATE TABLE IF NOT EXISTS payment_adjustments (
                provider_event_id TEXT PRIMARY KEY,
                order_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                amount_kopeks INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(order_id) REFERENCES payment_orders(id)
            )
        """)
        if "access_revoked_at" not in order_columns:
            database.execute("ALTER TABLE payment_orders ADD COLUMN access_revoked_at TEXT")
        database.execute("CREATE INDEX IF NOT EXISTS cv_promo_uses ON promo_redemptions(code)")
        database.execute("CREATE INDEX IF NOT EXISTS cv_latest_notifications ON notifications(user_id,id DESC)")
        database.execute("CREATE INDEX IF NOT EXISTS cv_recent_orders ON payment_orders(created_at DESC,id DESC)")
        database.execute("""
            CREATE INDEX IF NOT EXISTS cv_active_plans_v1
            ON payment_orders(user_id, kind, status, plan_slug, access_until)
            WHERE access_revoked_at IS NULL
        """)


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    with get_database() as database:
        user = database.execute("""
            SELECT id, username, email, description, balance_kopeks, created_at,
                   EXISTS(SELECT 1 FROM profile_avatars WHERE user_id=users.id) AS has_avatar,
                   (last_seen IS NULL OR last_seen < datetime('now','-60 seconds')) AS touch_seen,
                   CASE WHEN lifetime_access = 1 OR subscription_ends_at > CURRENT_TIMESTAMP
                     OR EXISTS (SELECT 1 FROM payment_orders AS p WHERE p.user_id = users.id
                       AND p.kind = 'plan' AND p.status = 'paid' AND p.access_revoked_at IS NULL
                       AND (p.plan_slug = 'lifetime' OR p.access_until > CURRENT_TIMESTAMP))
                     THEN 1 ELSE 0 END AS has_client_access
            FROM users WHERE id = ? AND banned = 0 AND session_version = ?
        """, (user_id, session.get("session_version", 0))).fetchone()
        if user and user["touch_seen"]:
            database.execute("UPDATE users SET last_seen = CURRENT_TIMESTAMP WHERE id = ?", (user_id,))
    if user is None:
        session.clear()
    return user


def require_user():
    user = current_user()
    if user is None:
        return None, redirect(url_for("login"))
    return user, None


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token

PLAN_CATALOG = {
    "month": {"name": "1 месяц", "price": 100, "old_price": 150, "support": "Стандартная поддержка"},
    "quarter": {"name": "3 месяца", "price": 350, "old_price": 400, "support": "Стандартная поддержка"},
    "lifetime": {"name": "Навсегда", "price": 550, "old_price": 700, "support": "Приоритетная поддержка 24/7"},
}

PALLY_API_BASE = "https://pal24.pro/api/v1"


def private_setting(filename):
    path = BASE_DIR / filename
    return path.read_text().strip() if path.exists() else ""


def is_owner(user):
    return user is not None and private_setting("owner_uid") == str(user["id"])


app.jinja_env.globals["is_owner"] = is_owner


ADMIN_SECTIONS = {
    "accounts": ("◎", "Аккаунты"), "balances": ("₽", "Балансы"),
    "subscriptions": ("◷", "Подписки"), "blocks": ("⊘", "Блокировки"),
    "promos": ("◇", "Промокоды"), "payments": ("▤", "Платежи"), "logs": ("≡", "Логи"),
}
ADMIN_LISTS = {
    "promos": """SELECT p.*, (SELECT COUNT(*) FROM promo_redemptions r WHERE r.code = p.code)
                 AS used FROM promo_codes p WHERE p.deleted_at IS NULL ORDER BY p.rowid DESC""",
    "payments": """SELECT id, user_id, kind, amount_kopeks, currency, status, created_at, paid_at
                   FROM payment_orders ORDER BY created_at DESC, id DESC""",
    "logs": "SELECT * FROM admin_log ORDER BY id DESC",
}
ADMIN_ACCOUNTS = """
    SELECT u.id, u.username, u.balance_kopeks, u.banned, u.created_at,
           (u.lifetime_access = 1 OR EXISTS (
               SELECT 1 FROM payment_orders WHERE user_id = u.id AND kind = 'plan'
                 AND status = 'paid' AND access_revoked_at IS NULL AND plan_slug = 'lifetime'
           )) AS lifetime,
           MAX(COALESCE(u.subscription_ends_at, ''), COALESCE((
               SELECT MAX(access_until) FROM payment_orders WHERE user_id = u.id
                 AND kind = 'plan' AND status = 'paid' AND access_revoked_at IS NULL
           ), '')) AS expires
    FROM users u
"""


@app.get("/admin")
def admin_panel():
    user, response = require_user()
    if response:
        return response
    if not is_owner(user):
        abort(403)

    section = request.args.get("section", "accounts")
    if section not in ADMIN_SECTIONS:
        abort(404)
    search = request.args.get("q", "").strip()[:100]
    page = max(1, min(request.args.get("page", 1, type=int), 1_000_000))
    paging = (26, (page - 1) * 25)
    with get_database() as database:
        if section in ADMIN_LISTS:
            rows = database.execute(ADMIN_LISTS[section] + " LIMIT ? OFFSET ?", paging).fetchall()
        else:
            rows = database.execute(ADMIN_ACCOUNTS + """
                WHERE (? = '' OR instr(lower(u.username), lower(?)) > 0 OR CAST(u.id AS TEXT) = ?)
                ORDER BY u.id DESC LIMIT ? OFFSET ?
            """, (search, search, search, *paging)).fetchall()

    return render_template(
        "admin.html", user=user, sections=ADMIN_SECTIONS, section=section,
        rows=rows[:25], search=search, page=page, has_next=len(rows) > 25,
        now=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), secrets=secrets,
    ), 200, {"Cache-Control": "private, no-store"}


@app.post("/admin/action")
def admin_action():
    user, response = require_user()
    if response:
        return response
    if not is_owner(user):
        abort(403)
    check_csrf()
    action = request.form.get("action")
    sections = {"credit": "balances", "debit": "balances", "grant": "subscriptions",
                "revoke": "subscriptions", "delete_promo": "promos",
                "ban": "blocks", "unban": "blocks", "promo": "promos"}
    operation = request.form.get("operation", "")
    if action not in sections or not re.fullmatch(r"[a-f0-9]{32}", operation):
        abort(400)
    try:
        with get_database() as database:
            database.execute("BEGIN IMMEDIATE")
            if database.execute("SELECT 1 FROM admin_log WHERE operation = ?", (operation,)).fetchone():
                raise ValueError("Это действие уже выполнено.")
            target, detail = apply_admin_action(database, user, action)
            database.execute("""
                INSERT INTO admin_log (operation, actor_id, target_id, action, detail)
                VALUES (?, ?, ?, ?, ?)
            """, (operation, user["id"], target, action, detail))
    except sqlite3.Error:
        app.logger.exception("Database error during admin action %s", action)
        flash("Не удалось сохранить изменения. Проверь журнал ошибок сайта.")
    except ValueError as error:
        flash(str(error))
    else:
        flash("Изменения сохранены.")
    return redirect(url_for("admin_panel", section=sections[action], q=request.form.get("target", "")), code=303)


def parse_ruble_amount():
    raw = request.form.get("amount", "").strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,7}(?:[.][0-9]{1,2})?", raw) or Decimal(raw) <= 0:
        raise ValueError("Укажи положительную сумму в рублях, до двух знаков после запятой.")
    return int(Decimal(raw) * 100)


def apply_admin_action(database, owner, action):
    if action == "delete_promo":
        code = request.form.get("code", "").strip()
        if not database.execute("""
            UPDATE promo_codes SET deleted_at=CURRENT_TIMESTAMP
            WHERE code=? AND deleted_at IS NULL
        """, (code,)).rowcount:
            raise ValueError("Промокод уже удалён или не найден.")
        return None, code
    if action == "promo":
        code = request.form.get("code", "").strip().lower()
        limit = request.form.get("limit", type=int)
        amount = parse_ruble_amount()
        if not re.fullmatch(r"[a-z0-9_-]{3,48}", code) or not limit or not 1 <= limit <= 1_000_000:
            raise ValueError("Укажи код из 3–48 латинских букв, цифр, дефисов или подчёркиваний и лимит 1–1 000 000.")
        if database.execute("SELECT 1 FROM promo_codes WHERE code = ?", (code,)).fetchone():
            raise ValueError("Этот код уже использовался. Выбери другое название.")
        database.execute("INSERT INTO promo_codes (code, amount_kopeks, activation_limit) VALUES (?, ?, ?)", (code, amount, limit))
        return None, f"{code} · {amount / 100:.2f} ₽ · лимит {limit}"

    target = request.form.get("target", type=int)
    if target is None or not 1 <= target < 2**63:
        raise ValueError("Некорректный UID.")
    account = database.execute(ADMIN_ACCOUNTS + " WHERE u.id = ?", (target,)).fetchone()
    if not account:
        raise ValueError("Аккаунт не найден.")
    if action in ("credit", "debit"):
        amount = parse_ruble_amount()
        signed_amount = amount if action == "credit" else -amount
        balance = account["balance_kopeks"] + signed_amount
        if not 0 <= balance < 2**63:
            raise ValueError("Недостаточно средств или превышен лимит баланса.")
        database.execute("UPDATE users SET balance_kopeks = ? WHERE id = ?", (balance, target))
        return target, f"{signed_amount / 100:+.2f} ₽"
    if action == "revoke":
        if not account["lifetime"] and account["expires"] <= datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"):
            raise ValueError("У аккаунта нет действующей подписки.")
        database.execute("UPDATE users SET lifetime_access=0, subscription_ends_at=NULL WHERE id=?", (target,))
        database.execute("""
            UPDATE payment_orders SET access_revoked_at=CURRENT_TIMESTAMP
            WHERE user_id=? AND kind='plan' AND status='paid' AND access_revoked_at IS NULL
              AND (plan_slug='lifetime' OR access_until > CURRENT_TIMESTAMP)
        """, (target,))
        return target, "Бессрочная" if account["lifetime"] else "До " + account["expires"] + " UTC"
    if action == "grant":
        plan = request.form.get("plan")
        if plan not in PLAN_CATALOG or account["lifetime"]:
            raise ValueError("Выбери доступный тариф для аккаунта без бессрочной подписки.")
        if plan == "lifetime":
            database.execute("UPDATE users SET lifetime_access = 1 WHERE id = ?", (target,))
            return target, "Навсегда"
        start = datetime.utcnow()
        if account["expires"]:
            start = max(start, datetime.fromisoformat(account["expires"]))
        expires = add_calendar_months(start, 1 if plan == "month" else 3).strftime("%Y-%m-%d %H:%M:%S")
        database.execute("UPDATE users SET subscription_ends_at = ? WHERE id = ?", (expires, target))
        return target, f"{PLAN_CATALOG[plan]['name']} · до {expires} UTC"
    if target == owner["id"]:
        raise ValueError("Владелец не может заблокировать свой аккаунт.")
    database.execute("UPDATE users SET banned = ? WHERE id = ?", (int(action == "ban"), target))
    if action == "ban":
        database.execute("UPDATE users SET session_version = session_version + 1 WHERE id = ?", (target,))
        database.execute("UPDATE launcher_tokens SET revoked_at = CURRENT_TIMESTAMP WHERE user_id = ?", (target,))
        database.execute("DELETE FROM launcher_device_requests WHERE approved_user_id = ?", (target,))
    return target, account["username"]


def pally_api(method, path, values=None):
    token = private_setting("pally_api_token")
    if not token:
        raise RuntimeError("Pally API token is not configured")
    values = values or {}
    url = PALLY_API_BASE + path
    body = None
    if method == "GET" and values:
        url += "?" + urlencode(values)
    elif method == "POST":
        body = urlencode(values).encode("utf-8")
    headers = {"Authorization": "Bearer " + token}
    if body is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = Request(url, data=body, headers=headers, method=method)
    with urlopen(req, timeout=15) as result:
        data = result.read(1024 * 1024)
    answer = json.loads(data.decode("utf-8"))
    if not isinstance(answer, dict):
        raise RuntimeError("Invalid Pally API response")
    return answer


def amount_to_kopeks(raw):
    try:
        value = Decimal(str(raw)) * 100
        if not value.is_finite() or value != value.to_integral_value():
            return None
        return int(value)
    except (InvalidOperation, ValueError):
        return None


def add_calendar_months(start, months):
    month_index = start.year * 12 + start.month - 1 + months
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return start.replace(year=year, month=month, day=day)


def create_pally_order(user, kind, amount_kopeks, plan_slug=None):
    shop_id = private_setting("pally_shop_id")
    if not shop_id or not private_setting("pally_api_token"):
        raise RuntimeError("Pally credentials are not configured")
    order_id = secrets.token_hex(16)
    with get_database() as database:
        database.execute("""
            INSERT INTO payment_orders (id, user_id, kind, plan_slug, amount_kopeks)
            VALUES (?, ?, ?, ?, ?)
        """, (order_id, user["id"], kind, plan_slug, amount_kopeks))
    answer = pally_api("POST", "/bill/create", {
        "amount": "{:.2f}".format(Decimal(amount_kopeks) / 100),
        "order_id": order_id,
        "description": "Cat Visuals: " + ("баланс" if kind == "balance" else PLAN_CATALOG[plan_slug]["name"]),
        "type": "normal",
        "shop_id": shop_id,
        "currency_in": "RUB",
        "custom": str(user["id"]),
        "payer_email": user["email"],
    })
    if str(answer.get("success", "")).lower() not in ("true", "1"):
        raise RuntimeError("Pally bill creation failed")
    bill_id = str(answer.get("bill_id", ""))
    payment_url = str(answer.get("link_page_url") or answer.get("link_url") or "")
    parsed = urlparse(payment_url)
    if not bill_id or parsed.scheme != "https" or parsed.hostname not in ("pally.info", "pal24.pro"):
        raise RuntimeError("Pally returned an invalid bill")
    with get_database() as database:
        database.execute("UPDATE payment_orders SET provider_bill_id = ? WHERE id = ?", (bill_id, order_id))
    return payment_url


def pally_webhook_data():
    if request.is_json:
        value = request.get_json(silent=True)
        return value if isinstance(value, dict) else {}
    return request.form.to_dict()


def pally_signature(parts, supplied):
    key = private_setting("pally_webhook_key") or private_setting("pally_api_token")
    if not key or not supplied:
        return False
    expected = hashlib.md5((":".join(parts) + ":" + key).encode("utf-8")).hexdigest().upper()
    return hmac.compare_digest(expected, str(supplied).upper())


def payment_order(order_id):
    with get_database() as database:
        return database.execute("SELECT * FROM payment_orders WHERE id = ?", (order_id,)).fetchone()


@app.post("/payment/pally/result")
def pally_result():
    data = pally_webhook_data()
    order_id = str(data.get("InvId", ""))
    raw_amount = str(data.get("OutSum", ""))
    order = payment_order(order_id)
    if not order or not pally_signature([raw_amount, order_id], data.get("SignatureValue")):
        abort(403)
    if (amount_to_kopeks(raw_amount) != order["amount_kopeks"]
            or str(data.get("CurrencyIn", "")).upper() != "RUB"
            or (data.get("custom") and str(data["custom"]) != str(order["user_id"]))):
        abort(400)
    status = str(data.get("Status", "")).upper()
    if status not in ("SUCCESS", "OVERPAID"):
        return "IGNORED"
    if order["status"] == "paid":
        return "YES"
    if order["status"] not in ("pending", "failed") or not order["provider_bill_id"]:
        abort(409)
    try:
        provider = pally_api("GET", "/bill/status", {"id": order["provider_bill_id"]})
    except (OSError, ValueError, RuntimeError, HTTPError, URLError):
        app.logger.exception("Could not verify Pally bill status")
        return "TEMPORARY ERROR", 503
    if (str(provider.get("status", "")).upper() not in ("SUCCESS", "OVERPAID")
            or str(provider.get("id", "")) != order["provider_bill_id"]
            or str(provider.get("order_id", "")) != order_id
            or str(provider.get("currency_in", "")).upper() != "RUB"
            or amount_to_kopeks(provider.get("amount")) != order["amount_kopeks"]):
        return "PAYMENT NOT VERIFIED", 409

    database = get_database()
    try:
        database.execute("BEGIN IMMEDIATE")
        current = database.execute("SELECT * FROM payment_orders WHERE id = ?", (order_id,)).fetchone()
        if current["status"] == "paid":
            return "YES"
        if current["status"] not in ("pending", "failed"):
            abort(409)
        if current["kind"] == "balance":
            database.execute("UPDATE users SET balance_kopeks = balance_kopeks + ? WHERE id = ?",
                             (current["amount_kopeks"], current["user_id"]))
            access_until = None
        else:
            access_until = None
            if current["plan_slug"] != "lifetime":
                now = datetime.utcnow()
                previous = database.execute("""
                    SELECT MAX(access_until) FROM payment_orders
                    WHERE user_id = ? AND kind = 'plan' AND status = 'paid' AND access_revoked_at IS NULL
                """, (current["user_id"],)).fetchone()[0]
                manual = database.execute("SELECT subscription_ends_at FROM users WHERE id = ?",
                                          (current["user_id"],)).fetchone()[0]
                for value in (previous, manual):
                    if value:
                        try:
                            now = max(now, datetime.fromisoformat(value))
                        except ValueError:
                            pass
                months = 1 if current["plan_slug"] == "month" else 3
                access_until = add_calendar_months(now, months).strftime("%Y-%m-%d %H:%M:%S")
        database.execute("""
            UPDATE payment_orders SET status = 'paid', paid_at = CURRENT_TIMESTAMP,
              access_until = ? WHERE id = ?
        """, (access_until, order_id))
        database.commit()
    finally:
        database.close()
    return "YES"


def pally_reversal(kind):
    data = pally_webhook_data()
    order_id = str(data.get("InvId", ""))
    bill_id = str(data.get("BillId", ""))
    payment_id = str(data.get("PaymentId", ""))
    event_id = str(data.get("Id", ""))
    order = payment_order(order_id)
    if not order or not bill_id or not payment_id or not event_id or bill_id != order["provider_bill_id"]:
        abort(400)
    if kind == "refund":
        raw_amount = str(data.get("Amount", ""))
        currency = str(data.get("Currency", ""))
        parts = [raw_amount, currency, bill_id, payment_id, event_id]
        amount = amount_to_kopeks(raw_amount)
        if currency.upper() != "RUB" or amount is None or amount <= 0:
            abort(400)
    else:
        parts = [bill_id, payment_id, event_id]
        amount = None
    if not pally_signature(parts, data.get("SignatureValue")):
        abort(403)
    if str(data.get("Status", "")).upper() != "SUCCESS":
        return "IGNORED"
    event_key = kind + ":" + event_id
    database = get_database()
    try:
        database.execute("BEGIN IMMEDIATE")
        if database.execute("SELECT 1 FROM payment_adjustments WHERE provider_event_id = ?", (event_key,)).fetchone():
            return "YES"
        current = database.execute("SELECT * FROM payment_orders WHERE id = ?", (order_id,)).fetchone()
        if current["status"] not in ("paid", "partially_refunded", "refunded"):
            return "NOT PAID", 409
        adjusted = database.execute("SELECT COALESCE(SUM(amount_kopeks), 0) FROM payment_adjustments WHERE order_id = ?",
                                    (order_id,)).fetchone()[0]
        remaining = max(0, current["amount_kopeks"] - adjusted)
        if kind == "refund" and amount > remaining:
            abort(400)
        if kind == "chargeback":
            amount = remaining
        database.execute("""
            INSERT INTO payment_adjustments (provider_event_id, order_id, kind, amount_kopeks)
            VALUES (?, ?, ?, ?)
        """, (event_key, order_id, kind, amount))
        if current["kind"] == "balance" and amount:
            database.execute("UPDATE users SET balance_kopeks = balance_kopeks - ? WHERE id = ?",
                             (amount, current["user_id"]))
        new_status = "chargeback" if kind == "chargeback" else (
            "refunded" if amount == remaining else "partially_refunded")
        database.execute("UPDATE payment_orders SET status = ? WHERE id = ?", (new_status, order_id))
        database.commit()
    finally:
        database.close()
    return "YES"


@app.post("/payment/pally/refund")
def pally_refund():
    return pally_reversal("refund")


@app.post("/payment/pally/chargeback")
def pally_chargeback():
    return pally_reversal("chargeback")


def check_csrf():
    supplied = request.form.get("csrf_token", "")
    expected = session.get("csrf_token", "")
    if not expected or not hmac.compare_digest(supplied, expected):
        abort(400, "Неверный токен формы. Обнови страницу и повтори попытку.")


def launcher_bearer_token():
    # Some CGI hosts omit Authorization before invoking Flask.
    authorization = request.headers.get("Authorization")
    if authorization is None:
        authorization = request.headers.get("X-CatVisuals-Authorization", "")
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() != "bearer" or not value or len(value) > 200:
        return None
    return value.strip()


def launcher_user():
    token = launcher_bearer_token()
    if not token:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with get_database() as database:
        return database.execute("""
            SELECT u.id, u.username,
                   (SELECT MAX(access_until) FROM payment_orders AS p
                     WHERE p.user_id = u.id AND p.kind = 'plan' AND p.status = 'paid' AND p.access_revoked_at IS NULL) AS paid_access_until,
                   u.subscription_ends_at,
                   CASE WHEN u.lifetime_access = 1 OR EXISTS
                     (SELECT 1 FROM payment_orders AS p WHERE p.user_id = u.id
                       AND p.kind = 'plan' AND p.plan_slug = 'lifetime' AND p.status = 'paid' AND p.access_revoked_at IS NULL)
                     THEN 1 ELSE 0 END AS lifetime_access,
                   CASE WHEN u.lifetime_access = 1 OR u.subscription_ends_at > CURRENT_TIMESTAMP
                     OR EXISTS (SELECT 1 FROM payment_orders AS p WHERE p.user_id = u.id
                       AND p.kind = 'plan' AND p.status = 'paid' AND p.access_revoked_at IS NULL
                       AND (p.plan_slug = 'lifetime' OR p.access_until > CURRENT_TIMESTAMP))
                     THEN 1 ELSE 0 END AS has_client_access
            FROM launcher_tokens AS t
            JOIN users AS u ON u.id = t.user_id
            WHERE t.token_hash = ? AND t.revoked_at IS NULL
              AND t.expires_at > CURRENT_TIMESTAMP AND u.banned = 0
        """, (token_hash,)).fetchone()


LAUNCHER_CLIENT_ID = "catvisuals-launcher"
LAUNCHER_SITE_ORIGIN = "https://catvisuals.ru"


def device_request_for_code(user_code):
    with get_database() as database:
        return database.execute("""
            SELECT id, user_code, approved_user_id, consumed_at
            FROM launcher_device_requests
            WHERE user_code = ? AND expires_at > CURRENT_TIMESTAMP
        """, (user_code,)).fetchone()


@app.post("/api/launcher/device/start")
def launcher_device_start():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or payload.get("client_id") != LAUNCHER_CLIENT_ID:
        return jsonify({"error": "Неизвестный лаунчер."}), 400
    ip_hash = hashlib.sha256((request.remote_addr or "unknown").encode("utf-8")).hexdigest()
    with get_database() as database:
        database.execute("DELETE FROM launcher_device_requests WHERE expires_at <= CURRENT_TIMESTAMP")
        count = database.execute("""
            SELECT COUNT(*) FROM launcher_device_requests
            WHERE created_ip_hash = ? AND consumed_at IS NULL
        """, (ip_hash,)).fetchone()[0]
        if count >= 20:
            return jsonify({"error": "Слишком много запросов. Попробуй позже."}), 429
        device_code = secrets.token_urlsafe(32)
        device_hash = hashlib.sha256(device_code.encode("utf-8")).hexdigest()
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        user_code = "".join(secrets.choice(alphabet) for _ in range(12))
        expires_at = (datetime.utcnow() + timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S")
        database.execute("""
            INSERT INTO launcher_device_requests
              (device_code_hash, user_code, created_ip_hash, expires_at)
            VALUES (?, ?, ?, ?)
        """, (device_hash, user_code, ip_hash, expires_at))
    verification_path = url_for("launcher_verify", user_code=user_code)
    response = jsonify({
        "device_code": device_code,
        "user_code": user_code,
        "verification_url": LAUNCHER_SITE_ORIGIN + verification_path,
        "expires_in": 600,
        "interval": 3,
    })
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/launcher/verify/<user_code>", methods=["GET", "POST"])
def launcher_verify(user_code):
    pending = device_request_for_code(user_code)
    if pending is None or pending["consumed_at"] is not None:
        abort(404, "Запрос входа не найден или срок его действия истёк.")
    user = current_user()
    if user is None:
        session["after_login"] = url_for("launcher_verify", user_code=user_code)
        return redirect(url_for("login"))
    if pending["approved_user_id"] is not None and pending["approved_user_id"] != user["id"]:
        abort(409, "Вход уже подтверждён другим аккаунтом.")
    if request.method == "POST":
        check_csrf()
        with get_database() as database:
            database.execute("""
                UPDATE launcher_device_requests
                SET approved_user_id = ?, approved_at = CURRENT_TIMESTAMP
                WHERE id = ? AND approved_user_id IS NULL
                  AND consumed_at IS NULL AND expires_at > CURRENT_TIMESTAMP
            """, (user["id"], pending["id"]))
        return redirect(url_for("launcher_verify", user_code=user_code))
    return render_template("launcher_verify.html", user=user, user_code=user_code,
                           approved=pending["approved_user_id"] is not None)


@app.get("/launcher/switch/<user_code>")
def launcher_switch_account(user_code):
    pending = device_request_for_code(user_code)
    if pending is None or pending["approved_user_id"] is not None:
        abort(404)
    session.clear()
    session["after_login"] = url_for("launcher_verify", user_code=user_code)
    return redirect(url_for("login"))


@app.post("/api/launcher/device/poll")
def launcher_device_poll():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or payload.get("client_id") != LAUNCHER_CLIENT_ID:
        return jsonify({"error": "Неизвестный лаунчер."}), 400
    device_code = payload.get("device_code")
    if not isinstance(device_code, str) or not 30 <= len(device_code) <= 200:
        return jsonify({"error": "Неверный код устройства."}), 400
    device_hash = hashlib.sha256(device_code.encode("utf-8")).hexdigest()
    database = get_database()
    try:
        database.execute("BEGIN IMMEDIATE")
        pending = database.execute("""
            SELECT id, approved_user_id, consumed_at, expires_at
            FROM launcher_device_requests WHERE device_code_hash = ?
        """, (device_hash,)).fetchone()
        if pending is None:
            return jsonify({"error": "Запрос входа не найден."}), 404
        if pending["expires_at"] <= datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"):
            return jsonify({"error": "Срок подтверждения истёк."}), 410
        if pending["consumed_at"] is not None:
            return jsonify({"error": "Код уже использован."}), 410
        if pending["approved_user_id"] is None:
            return jsonify({"status": "pending"}), 202
        if not database.execute("SELECT 1 FROM users WHERE id = ? AND banned = 0",
                                (pending["approved_user_id"],)).fetchone():
            abort(403)
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        expires_at = (datetime.utcnow() + timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
        database.execute("UPDATE launcher_device_requests SET consumed_at = CURRENT_TIMESTAMP WHERE id = ?", (pending["id"],))
        database.execute(
            "INSERT INTO launcher_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
            (pending["approved_user_id"], token_hash, expires_at),
        )
        database.commit()
    finally:
        database.close()
    response = jsonify({"status": "approved", "token": token, "token_type": "Bearer", "expires_at": expires_at})
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/api/mod/login")
def mod_login():
    if request.content_length is None or request.content_length > 8192:
        abort(413)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        abort(400)
    email, password = payload.get("email"), payload.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        abort(400)
    email = email.strip().lower()
    if not 3 <= len(email) <= 254 or not 1 <= len(password) <= 512:
        abort(400)
    ip = request.remote_addr or "unknown"
    with get_database() as database:
        database.execute("BEGIN IMMEDIATE")
        database.execute("DELETE FROM mod_login_attempts WHERE attempted_at <= datetime('now', '-15 minutes')")
        attempts = database.execute("""
            SELECT SUM(ip = ?), SUM(email = ?) FROM mod_login_attempts WHERE ip = ? OR email = ?
        """, (ip, email, ip, email)).fetchone()
        if (attempts[0] or 0) >= 30 or (attempts[1] or 0) >= 8:
            return jsonify(error="Слишком много попыток. Попробуйте позже."), 429
        attempt = database.execute("INSERT INTO mod_login_attempts (ip, email) VALUES (?, ?)", (ip, email)).lastrowid
        user = database.execute(
            "SELECT id, password_hash, email_confirmed, banned FROM users WHERE email = ?", (email,)
        ).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify(error="Неверная почта или пароль."), 401
    if user["banned"]:
        return jsonify(error="Аккаунт заблокирован."), 403
    if user["email_confirmed"] == 0:
        return jsonify(error="Подтвердите почту на сайте CatVisuals."), 403
    remember = payload.get("remember") is True
    token = secrets.token_urlsafe(32)
    with get_database() as database:
        database.execute("DELETE FROM mod_login_attempts WHERE id = ?", (attempt,))
        database.execute("DELETE FROM launcher_tokens WHERE expires_at <= CURRENT_TIMESTAMP")
        database.execute("""
            INSERT INTO launcher_tokens (user_id, token_hash, expires_at)
            VALUES (?, ?, CASE WHEN ? THEN '9999-12-31 23:59:59' ELSE datetime('now', '+12 hours') END)
        """, (user["id"], hashlib.sha256(token.encode()).hexdigest(), remember))
    response = jsonify(token=token, remembered=remember)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/launcher/me")
def launcher_me():
    user = launcher_user()
    if user is None:
        return jsonify({"error": "Токен недействителен или истёк."}), 401
    response = jsonify({
        "user_id": user["id"],
        "username": user["username"],
        "role": "owner" if is_owner(user) else "member",
        "cosmetics": owned_cosmetics(user["id"]),
        "access_active": bool(user["has_client_access"]),
        "lifetime_access": bool(user["lifetime_access"]),
        "subscription_ends_at": max(
            (value for value in (user["subscription_ends_at"], user["paid_access_until"]) if value),
            default=None,
        ),
    })
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/api/launcher/logout")
def launcher_logout():
    user = launcher_user()
    token = launcher_bearer_token()
    if user is None or token is None:
        return jsonify({"error": "Токен недействителен или истёк."}), 401
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with get_database() as database:
        database.execute(
            "UPDATE launcher_tokens SET revoked_at = CURRENT_TIMESTAMP WHERE token_hash = ?",
            (token_hash,),
        )
    return jsonify({"ok": True})


@app.get("/api/site-bar")
def site_bar():
    return render_template("site_bar.html", user=current_user()), 200, {
        "Cache-Control": "private, no-store",
        "Vary": "Cookie",
    }


@app.get("/api/session")
def session_status():
    user = current_user()
    response = jsonify({
        "authenticated": user is not None,
        "username": user["username"] if user else None,
        "account_url": url_for("home") if user else None,
    })
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        return redirect(url_for("home", payment="returned"), code=303)
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    if request.args.get("payment") == "returned":
        flash("Возврат с оплаты выполнен. Баланс или подписка обновятся после подтверждения платежа Pally.")
    return render_template("dashboard.html", user=user, fabric_api_url=FABRIC_API_URL)




@app.get("/friends")
def friends():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    with get_database() as database:
        connections = database.execute("""
            SELECT u.id, u.username, f.sender_id, f.accepted
            FROM friendships f JOIN users u
                ON u.id = CASE WHEN f.low_id = ? THEN f.high_id ELSE f.low_id END
            WHERE ? IN (f.low_id, f.high_id)
            ORDER BY u.username
        """, (user["id"], user["id"])).fetchall()
    return render_template("friends.html", user=user, connections=connections)


@app.post("/friends")
def update_friends():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    check_csrf()
    uid = user["id"]
    action = request.form.get("action")
    with get_database() as database:
        database.execute("BEGIN IMMEDIATE")
        if action == "send":
            username = request.form.get("username", "").strip()
            target = database.execute("""
                SELECT id FROM users WHERE username = ? AND email_confirmed IS NOT 0
            """, (username,)).fetchone()
            if target is None or target["id"] == uid:
                flash("Укажи точный ник другого игрока.")
            else:
                low, high = sorted((uid, target["id"]))
                changed = database.execute("""
                    INSERT INTO friendships (low_id, high_id, sender_id)
                    VALUES (?, ?, ?) ON CONFLICT (low_id, high_id) DO NOTHING
                """, (low, high, uid)).rowcount
                if changed:
                    notify(database, target["id"], f'{user["username"]} отправил заявку в друзья.', "friends")
                flash("Заявка отправлена." if changed else "Заявка или дружба уже существует.")
        else:
            target_id = request.form.get("target_id", type=int)
            if target_id is None or not 0 < target_id < 2**63 or uid == target_id:
                abort(400)
            low, high = sorted((uid, target_id))
            if action == "accept":
                accepted = database.execute("""
                    UPDATE friendships SET accepted = 1
                    WHERE low_id = ? AND high_id = ? AND sender_id != ? AND accepted = 0
                """, (low, high, uid)).rowcount
                if accepted:
                    notify(database, target_id, f'{user["username"]} принял заявку в друзья.', "friends")
            elif action == "remove":
                database.execute("DELETE FROM friendships WHERE low_id = ? AND high_id = ?", (low, high))
            else:
                abort(400)
    destination = request.form.get("return_to")
    if destination not in ("home", "notifications", "friends", "community"):
        destination = "friends"
    return redirect(url_for(destination), code=303)


def email_serializer():
    return URLSafeTimedSerializer(app.secret_key, salt="catvisuals-email-confirmation")


def send_confirmation(user_id, address):
    with get_database() as database:
        reserved = database.execute("""
            UPDATE users SET verification_sent_at = CURRENT_TIMESTAMP
            WHERE id = ? AND email_confirmed = 0 AND
                (verification_sent_at IS NULL OR verification_sent_at < datetime('now', '-2 minutes'))
        """, (user_id,)).rowcount
    if not reserved:
        return
    try:
        config = json.loads(private_setting("smtp_settings.json"))
        token = email_serializer().dumps([user_id, address])
        link = "https://catvisuals.ru" + url_for("confirm_email", token=token)
        message = EmailMessage()
        message["From"] = config["sender"]
        message["To"] = address
        message["Subject"] = "Cat Visuals — подтверждение почты"
        message.set_content("Открой ссылку и нажми «Подтвердить почту». Ссылка действует 24 часа.\n\n" + link)
        with smtplib.SMTP_SSL(config["host"], int(config.get("port", 465)),
                              timeout=8, context=ssl.create_default_context()) as smtp:
            smtp.login(config["username"], config["password"])
            smtp.send_message(message)
    except (OSError, ValueError, KeyError, TypeError):
        app.logger.warning("Could not send email confirmation")
        flash("Не удалось отправить письмо. Попробуй снова войти через две минуты.")
    else:
        flash("Письмо отправлено. Открой ссылку в нём, чтобы подтвердить почту.")


@app.route("/email/confirm/<token>", methods=["GET", "POST"])
def confirm_email(token):
    try:
        uid, email = email_serializer().loads(token, max_age=86400)
    except BadData:
        flash("Ссылка недействительна или устарела. Войди, чтобы получить новую.")
        return redirect(url_for("login"))
    if request.method == "GET":
        return render_template("confirm_email.html", user=current_user()), 200, {"Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}
    check_csrf()
    with get_database() as database:
        confirmed = database.execute("UPDATE users SET email_confirmed = 1 WHERE id = ? AND email = ? AND email_confirmed = 0",
                         (uid, email)).rowcount
        if confirmed:
            notify(database, uid, "Добро пожаловать!", "home")
    flash("Почта подтверждена. Теперь можно войти.")
    return redirect(url_for("login"), code=303)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not 3 <= len(username) <= 24:
            flash("Ник должен содержать от 3 до 24 символов.")
        elif not username.replace("_", "").isalnum():
            flash("В нике разрешены буквы, цифры и знак подчёркивания.")
        elif len(email) > 254 or not re.fullmatch(
                r"[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
                r"@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", email
        ):
            flash("Укажи корректный адрес почты.")
        elif len(password) < 12:
            flash("Пароль должен содержать не менее 12 символов.")
        else:
            try:
                with get_database() as database:
                    created = database.execute(
                        "INSERT INTO users (username, email, password_hash, email_confirmed) VALUES (?, ?, ?, 0)",
                        (username, email, generate_password_hash(password)),
                    )
                send_confirmation(created.lastrowid, email)
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Такой ник или адрес почты уже используется.")
    return render_template("auth_screen.html", user=current_user(), mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_database() as database:
            user = database.execute(
                "SELECT id, username, password_hash, email_confirmed, banned, session_version FROM users WHERE email = ?", (email,)
            ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            if user["banned"]:
                flash("Аккаунт заблокирован.")
                return redirect(url_for("login"), code=303)
            if user["email_confirmed"] == 0:
                send_confirmation(user["id"], email)
                flash("Для входа сначала подтверди почту.")
                return redirect(url_for("login"), code=303)
            after_login = session.get("after_login")
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            session["session_version"] = user["session_version"]
            csrf_token()
            flash(f'Добро пожаловать! {user["username"]}')
            return redirect(after_login or url_for("home"))
        flash("Неверная почта или пароль.")
    return render_template("auth_screen.html", user=current_user(), mode="login")


@app.get("/logout")
def logout():
    session.clear()
    return render_template("auth_screen.html", user=current_user(), mode="logout")


def avatar_png(upload, width, height):
    """Encode only bounded RGBA pixels, never store client-supplied PNG chunks."""
    if not width or not height or not (1 <= width <= 256 and 1 <= height <= 256):
        raise ValueError
    stride = width * 4
    size = stride * height
    pixels = upload.stream.read(size + 1)
    if len(pixels) != size:
        raise ValueError

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    rows = b"".join(b"\x00" + pixels[i:i + stride] for i in range(0, size, stride))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


@app.route("/profile/edit", methods=["GET", "POST"])
def edit_profile():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    if request.method == "POST":
        if request.content_length is None or request.content_length > 3 * 1024 * 1024 + 16384:
            flash("Файл слишком большой. Максимум 3 МБ.")
            return redirect(url_for("edit_profile"), code=303)
        check_csrf()
        description = request.form.get("description", "").strip()
        upload = request.files.get("avatar")
        image = None
        if len(description) > 180:
            flash("Описание не должно быть длиннее 180 символов.")
            return redirect(url_for("edit_profile"), code=303)
        pixels = request.files.get("avatar_pixels")
        if pixels is not None:
            try:
                image = avatar_png(pixels, request.form.get("avatar_width", type=int),
                                   request.form.get("avatar_height", type=int))
            except ValueError:
                flash("Не удалось прочитать аватарку. Выбери изображение ещё раз.")
                return redirect(url_for("edit_profile"), code=303)
        elif upload and upload.filename:
            try:
                from PIL import Image, ImageOps
            except ImportError:
                app.logger.warning("Avatar requires browser conversion when Pillow is unavailable")
                flash("Включи JavaScript и обнови страницу для загрузки аватарки.")
                return redirect(url_for("edit_profile"), code=303)
            try:
                formats = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}
                expected = formats.get(Path(upload.filename).suffix.lower())
                data = upload.stream.read(3 * 1024 * 1024 + 1)
                if expected is None or len(data) > 3 * 1024 * 1024:
                    raise ValueError
                with Image.open(BytesIO(data), formats=[expected]) as source:
                    if source.width > 4096 or source.height > 4096:
                        raise ValueError
                    avatar = ImageOps.exif_transpose(source).convert("RGBA")
                    avatar.thumbnail((256, 256))
                    output = BytesIO()
                    avatar.save(output, format="PNG")
                    image = output.getvalue()
            except (OSError, ValueError, Image.DecompressionBombError):
                flash("Выбери PNG, JPG или JPEG до 3 МБ и 4096 × 4096 пикселей.")
                return redirect(url_for("edit_profile"), code=303)
        with get_database() as database:
            database.execute("UPDATE users SET description = ? WHERE id = ?", (description, user["id"]))
            if image is not None:
                database.execute(
                    "INSERT OR REPLACE INTO profile_avatars (user_id, image) VALUES (?, ?)",
                    (user["id"], image),
                )
        flash("Профиль сохранён.")
        return redirect(url_for("home"), code=303)
    return render_template("edit_profile.html", user=user)


@app.get("/profile/avatar")
def profile_avatar():
    with get_database() as database:
        row = database.execute(
            "SELECT image FROM profile_avatars WHERE user_id = ?", (session.get("user_id"),)
        ).fetchone()
    if row is None:
        return redirect("/assets/images/cat.svg", code=302)
    return app.response_class(row["image"], mimetype="image/png")


@app.after_request
def prevent_account_html_caching(response):
    if session.get("user_id") and response.mimetype == "text/html":
        response.headers["Cache-Control"] = "private, no-store"
    return response


@app.after_request
def avatar_response_headers(response):
    if request.endpoint == "profile_avatar":
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.route("/topup", methods=["GET", "POST"])
def topup():
    if request.method == "POST":
        return redirect(url_for("topup", payment="failed"), code=303)
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    if request.args.get("payment") == "failed":
        flash("Платёж не завершён. Попробуй ещё раз или выбери другую сумму.")
    return render_template("topup.html", user=user)


CLIENT_JAR = BASE_DIR / "client_files" / "catvisuals-1.21.4.jar"
FABRIC_API_URL = "https://modrinth.com/mod/fabric-api/version/0.119.4%2B1.21.4"


def require_client_access():
    user, response = require_user()
    if response:
        return user, response
    if not user["has_client_access"]:
        flash("Скачивание доступно после оплаты подписки.")
        return user, redirect(url_for("home"))
    return user, None


@app.get("/download")
def download_client():
    user, response = require_client_access()
    if response:
        return response
    available = CLIENT_JAR.is_file()
    return render_template(
        "download.html", user=user, available=available, fabric_api_url=FABRIC_API_URL
    ), (200 if available else 503), {"Cache-Control": "private, no-store"}


@app.get("/download/client.jar")
def download_client_file():
    _, response = require_client_access()
    if response:
        return response
    response = send_from_directory(
        CLIENT_JAR.parent, CLIENT_JAR.name, as_attachment=True,
        mimetype="application/java-archive",
    )
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/plans/<plan_slug>")
def plan_details(plan_slug):
    plan = PLAN_CATALOG.get(plan_slug)
    if plan is None:
        abort(404)
    return render_template("plan_details.html", plan=plan, user=current_user(), purchase_id=secrets.token_hex(16))


@app.post("/plans/<plan_slug>/pay")
def pay_for_plan(plan_slug):
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    plan = PLAN_CATALOG.get(plan_slug)
    if plan is None:
        abort(404)
    check_csrf()
    purchase_id = request.form.get("purchase_id", "")
    if len(purchase_id) != 32 or any(char not in "0123456789abcdef" for char in purchase_id):
        abort(400)
    order_id = "balance-{}-{}".format(user["id"], purchase_id)
    price = plan["price"] * 100

    with get_database() as database:
        database.execute("BEGIN IMMEDIATE")
        if database.execute("SELECT 1 FROM payment_orders WHERE id = ?", (order_id,)).fetchone():
            flash("Эта покупка уже подтверждена.")
            return redirect(url_for("home"), code=303)
        account = database.execute(
            "SELECT lifetime_access, subscription_ends_at FROM users WHERE id = ?", (user["id"],)
        ).fetchone()
        active_orders = database.execute("""
            SELECT MAX(plan_slug = 'lifetime'), MAX(access_until)
            FROM payment_orders WHERE user_id = ? AND kind = 'plan' AND status = 'paid' AND access_revoked_at IS NULL
        """, (user["id"],)).fetchone()
        if not account or account["lifetime_access"] or active_orders[0]:
            flash("Покупка недоступна. Проверь доступ в личном кабинете.")
            return redirect(url_for("home"), code=303)
        debit = database.execute("""
            UPDATE users SET balance_kopeks = balance_kopeks - ?
            WHERE id = ? AND balance_kopeks >= ?
        """, (price, user["id"], price))
        if not debit.rowcount:
            flash("Недостаточно средств. Пополни баланс и вернись к покупке.")
            return redirect(url_for("plan_details", plan_slug=plan_slug), code=303)

        access_until = None
        if plan_slug != "lifetime":
            start = datetime.utcnow()
            for value in (account["subscription_ends_at"], active_orders[1]):
                if value:
                    try:
                        start = max(start, datetime.fromisoformat(value[:19]))
                    except ValueError:
                        continue
            months = 1 if plan_slug == "month" else 3
            access_until = add_calendar_months(start, months).strftime("%Y-%m-%d %H:%M:%S")
        database.execute("""
            INSERT INTO payment_orders
                (id, user_id, kind, plan_slug, amount_kopeks, status, paid_at, access_until)
            VALUES (?, ?, 'plan', ?, ?, 'paid', CURRENT_TIMESTAMP, ?)
        """, (order_id, user["id"], plan_slug, price, access_until))

        notify(database, user["id"], f'Тариф «{plan["name"]}» активирован.', "home")

    flash("Тариф «{}» активирован. С баланса списано {} ₽.".format(plan["name"], plan["price"]))
    return redirect(url_for("home"), code=303)


@app.post("/topup/select")
def select_topup():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    check_csrf()
    try:
        amount = int(request.form.get("amount", ""))
    except ValueError:
        amount = 0
    if not 1 <= amount <= 100000:
        flash("Укажи сумму от 1 до 100 000 ₽.")
        return redirect(url_for("topup"))
    try:
        payment_url = create_pally_order(user, "balance", amount * 100)
    except (OSError, ValueError, RuntimeError, HTTPError, URLError):
        app.logger.exception("Could not create Pally balance bill")
        flash("Платёж временно недоступен. Попробуй позже.")
        return redirect(url_for("topup"))
    return redirect(payment_url, code=303)


@app.post("/promo")
def redeem_promo():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    check_csrf()
    code = request.form.get("code", "").strip().lower()
    database = get_database()
    try:
        database.execute("BEGIN IMMEDIATE")
        promo = database.execute("""
            SELECT p.*, (SELECT COUNT(*) FROM promo_redemptions WHERE code = p.code) AS used
            FROM promo_codes p WHERE p.code = ? AND p.deleted_at IS NULL
        """, (code,)).fetchone()
        if promo is None:
            flash("Промокод не найден.")
            return redirect(url_for("topup"))
        if promo["activation_limit"] is not None and promo["used"] >= promo["activation_limit"]:
            flash("Лимит активаций исчерпан.")
            return redirect(url_for("topup"))
        amount = promo["amount_kopeks"]
        database.execute(
            "INSERT INTO promo_redemptions (user_id, code, amount_kopeks) VALUES (?, ?, ?)",
            (user["id"], code, amount),
        )
        database.execute(
            "UPDATE users SET balance_kopeks = balance_kopeks + ? WHERE id = ?",
            (amount, user["id"]),
        )
        database.commit()
        flash(f"Промокод активирован: +{amount / 100:.2f} ₽ на баланс.")
    except sqlite3.IntegrityError:
        database.rollback()
        flash("Ты уже использовал этот промокод.")
    finally:
        database.close()
    return redirect(url_for("topup"))


def notify(database, user_id, message, destination):
    database.execute(
        "INSERT INTO notifications (user_id, message, destination) VALUES (?, ?, ?)",
        (user_id, message, destination),
    )


@app.context_processor
def notification_count():
    user_id = session.get("user_id")
    if not user_id:
        return {"unread_count": 0}
    with get_database() as database:
        count = database.execute(
            "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND read_at IS NULL",
            (user_id,),
        ).fetchone()[0]
        preview = database.execute(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 6",
            (user_id,),
        ).fetchall()
        requests = database.execute("""
            SELECT u.id, u.username FROM friendships f JOIN users u ON u.id = f.sender_id
            WHERE ? IN (f.low_id, f.high_id) AND f.sender_id != ? AND f.accepted = 0
            ORDER BY u.username LIMIT 10
        """, (user_id, user_id)).fetchall()
    return {"unread_count": count, "notification_preview": preview, "incoming_requests": requests}


@app.route("/notifications", methods=["GET", "POST"])
def notifications():
    user, response = require_user()
    if response:
        return response
    with get_database() as database:
        if request.method == "POST":
            check_csrf()
            database.execute(
                "UPDATE notifications SET read_at = CURRENT_TIMESTAMP WHERE user_id = ? AND read_at IS NULL",
                (user["id"],),
            )
            return redirect(url_for("notifications"), code=303)
        items = database.execute(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 100", (user["id"],)
        ).fetchall()
    return render_template("notifications.html", user=user, items=items)


COMMUNITY_FILES = BASE_DIR / "community_files"


def community_catalog():
    raw = private_setting("community_catalog.json")
    products = {}
    for product in json.loads(raw or "[]"):
        slug, filename, price = product["id"], product["file"], product["price_kopeks"]
        if (not re.fullmatch(r"[a-z0-9-]+", slug) or slug in products
                or product["kind"] not in ("config", "resourcepack")
                or type(price) is not int or not 0 < price <= 10_000_000
                or not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*\.zip", filename)):
            raise ValueError("Invalid community product")
        products[slug] = product
    with get_database() as database:
        listings = database.execute("""
            SELECT l.id, l.seller_id, l.kind, l.name, l.description, l.price_kopeks,
                   u.username AS seller, u.banned AS seller_banned
            FROM community_listings l JOIN users u ON u.id = l.seller_id
            ORDER BY l.rowid DESC
        """).fetchall()
    for listing in listings:
        products.setdefault(listing["id"], dict(listing))
    return products


COMMUNITY_CATEGORIES = {"config": "Конфиги", "resourcepack": "Ресурспаки"}


COMMUNITY_UPLOAD_LIMIT = 16 * 1024 * 1024


@app.post("/community/category/<kind>/sell")
def sell_community_product(kind):
    user, response = require_user()
    if response:
        return response
    if kind not in COMMUNITY_CATEGORIES:
        abort(404)
    if request.content_length is None or request.content_length > COMMUNITY_UPLOAD_LIMIT + 32768:
        abort(413)
    check_csrf()
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    upload = request.files.get("archive")
    file_format = "kot" if kind == "config" else "zip"
    back = url_for("community", kind=kind)
    try:
        amount = parse_ruble_amount()
        if not 3 <= len(name) <= 80 or not 1 <= len(description) <= 500:
            raise ValueError("Укажи название (3–80 символов) и описание (до 500 символов).")
        if amount > 10_000_000:
            raise ValueError("Максимальная цена — 100 000 ₽.")
        if not upload or not upload.filename.lower().endswith("." + file_format):
            raise ValueError(f"Прикрепи файл .{file_format}.")
        archive = upload.stream.read(COMMUNITY_UPLOAD_LIMIT + 1)
        if not 0 < len(archive) <= COMMUNITY_UPLOAD_LIMIT:
            raise ValueError("Файл должен быть непустым и не больше 16 МБ.")
        if kind == "resourcepack":
            with zipfile.ZipFile(BytesIO(archive)) as zipped:
                files = [entry for entry in zipped.infolist() if not entry.is_dir()]
                if (not files or len(files) > 5000 or sum(entry.file_size for entry in files) > 128 * 1024 * 1024
                        or any(entry.flag_bits & 1 or entry.filename.startswith(("/", "\\"))
                               or ".." in entry.filename.replace("\\", "/").split("/")
                               or re.match(r"^[A-Za-z]:", entry.filename)
                               or (entry.external_attr >> 16) & 0o170000 == 0o120000
                               for entry in files)):
                    raise ValueError("В ZIP есть неподдерживаемые файлы или превышен лимит распаковки.")
                if kind == "resourcepack" and "pack.mcmeta" not in {entry.filename for entry in files}:
                    raise ValueError("В корне ZIP ресурспака должен быть pack.mcmeta.")
    except (ValueError, zipfile.BadZipFile) as error:
        flash(str(error) if isinstance(error, ValueError) else "ZIP повреждён или имеет неверный формат.")
        return redirect(back, code=303)
    with get_database() as database:
        database.execute("""
            INSERT INTO community_listings (id, seller_id, kind, name, description, price_kopeks, archive, file_format)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, ("listing-" + secrets.token_hex(16), user["id"], kind, name, description, amount, archive, file_format))
    flash("Товар выставлен на продажу.")
    return redirect(back, code=303)


# Stable item identifiers shared with the client. Prices are in whole rubles.
COSMETIC_GROUPS = {
    "Аксессуары": [
        ("headphones", "Наушники", 89, True), ("glasses", "Очки", 69, True),
        ("scarf", "Шарф", 99, True), ("bow_tie", "Бабочка", 59, True),
    ],
    "Головные уборы": [
        ("crown", "Корона", 79, False), ("top_hat", "Цилиндр", 65, False),
        ("cat_ears", "Кошачьи ушки", 50, False), ("cap", "Кепка", 59, True),
        ("wizard", "Чародей", 89, True), ("halo", "Нимб", 69, True),
    ],
    "На спину": [
        ("wings", "Крылья", 120, False), ("katanas", "Катаны", 99, False),
        ("backpack", "Рюкзак", 69, False), ("quiver", "Колчан", 89, True),
        ("rocket", "Ракета", 79, True), ("shield", "Щит", 65, True),
    ],
    "Питомцы": [
        ("cat", "Кот", 79, False), ("fox", "Лиса", 89, False),
        ("spirit", "Дух", 69, False), ("bunny", "Заяц", 75, True),
        ("dragon", "Дракон", 99, True), ("bee", "Пчела", 79, True),
    ],
}
COSMETICS = {slug: (name, price * 100) for group in COSMETIC_GROUPS.values()
             for slug, name, price, _ in group}


def owned_cosmetics(user_id):
    with get_database() as db:
        return [r[0] for r in db.execute(
            "SELECT slug FROM cosmetic_purchases WHERE user_id = ? ORDER BY slug", (user_id,)
        )]


@app.get("/community/cosmetics")
def cosmetics():
    user, response = require_user()
    if response:
        session["after_login"] = url_for("cosmetics")
        return response
    return render_template("cosmetics.html", user=user, groups=COSMETIC_GROUPS,
                           owned=owned_cosmetics(user["id"]))


@app.post("/community/cosmetics/<slug>/buy")
def buy_cosmetic(slug):
    user, response = require_user()
    if response:
        return response
    check_csrf()
    if slug not in COSMETICS:
        abort(404)
    name, price = COSMETICS[slug]
    uid = user["id"]
    with get_database() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM cosmetic_purchases WHERE user_id=? AND slug=?",
                      (uid, slug)).fetchone():
            message = f"«{name}» уже в коллекции."
        elif not db.execute("""
            UPDATE users SET balance_kopeks=balance_kopeks-?
            WHERE id=? AND banned=0 AND session_version=? AND balance_kopeks>=?
        """, (price, uid, session.get("session_version", 0), price)).rowcount:
            message = "Покупка не прошла. Проверь баланс и статус аккаунта."
        else:
            db.execute("INSERT INTO cosmetic_purchases(user_id,slug,price_kopeks) VALUES(?,?,?)",
                       (uid, slug, price))
            message = f"«{name}» в коллекции. Списано {price // 100} ₽."
            notify(db, uid, message, "cosmetics")
    flash(message)
    return redirect(url_for("cosmetics"), code=303)


@app.get("/community", defaults={"kind": None})
@app.get("/community/category/<kind>")
def community(kind):
    user, response = require_user()
    if response:
        session["after_login"] = url_for("community", kind=kind)
        return response
    if kind is None:
        return render_template("community.html", user=user, categories=COMMUNITY_CATEGORIES)
    if kind not in COMMUNITY_CATEGORIES:
        abort(404)
    with get_database() as database:
        owned = {row[0] for row in database.execute(
            "SELECT product_id FROM community_purchases WHERE user_id = ?", (user["id"],)
        )}
    products = {slug: product for slug, product in community_catalog().items() if product["kind"] == kind and (not product.get("seller_banned") or slug in owned)}
    return render_template("community.html", user=user, kind=kind,
                           title=COMMUNITY_CATEGORIES[kind], products=products, owned=owned)


@app.post("/community/<slug>/buy")
def buy_community_product(slug):
    user, response = require_user()
    if response:
        return response
    check_csrf()
    product = community_catalog().get(slug)
    if not product or ("file" in product and not (COMMUNITY_FILES / product["file"]).is_file()):
        abort(404)
    price = product["price_kopeks"]
    seller_id = product.get("seller_id")
    with get_database() as database:
        database.execute("BEGIN IMMEDIATE")
        seller = database.execute(
            "SELECT balance_kopeks, banned FROM users WHERE id = ?", (seller_id,)
        ).fetchone() if seller_id else None
        if seller_id == user["id"]:
            flash("Свой товар можно скачать прямо с витрины.")
        elif seller_id and (not seller or seller["banned"] or seller["balance_kopeks"] + price >= 2**63):
            flash("Этот товар сейчас недоступен.")
        elif database.execute(
            "SELECT 1 FROM community_purchases WHERE user_id = ? AND product_id = ?", (user["id"], slug)
        ).fetchone():
            flash("Этот товар уже куплен.")
        elif not database.execute("""
            UPDATE users SET balance_kopeks = balance_kopeks - ?
            WHERE id = ? AND balance_kopeks >= ?
        """, (price, user["id"], price)).rowcount:
            flash("Недостаточно средств. Пополни баланс и попробуй снова.")
        else:
            database.execute(
                "INSERT INTO community_purchases (user_id, product_id, price_kopeks) VALUES (?, ?, ?)",
                (user["id"], slug, price),
            )
            if seller_id:
                database.execute(
                    "UPDATE users SET balance_kopeks = balance_kopeks + ? WHERE id = ?", (price, seller_id)
                )
                notify(database, seller_id, f'Товар «{product["name"]}» куплен. На баланс начислено {price / 100:.2f} ₽.', "community")
            notify(database, user["id"], f'Покупка «{product["name"]}» доступна для скачивания.', "community")
            flash("Покупка оформлена.")
    return redirect(url_for("community", kind=product["kind"]), code=303)


@app.get("/community/<slug>/download")
def download_community_product(slug):
    user, response = require_user()
    if response:
        return response
    product = community_catalog().get(slug)
    with get_database() as database:
        owned = database.execute(
            "SELECT 1 FROM community_purchases WHERE user_id = ? AND product_id = ?", (user["id"], slug)
        ).fetchone()
        if not product or (not owned and product.get("seller_id") != user["id"]):
            abort(404)
        if product.get("seller_id"):
            archive = database.execute("SELECT archive, file_format FROM community_listings WHERE id = ?", (slug,)).fetchone()
            if archive is None:
                abort(404)
            file_format = archive["file_format"]
            response = send_file(
                BytesIO(archive["archive"]), as_attachment=True,
                download_name=slug + "." + file_format,
                mimetype="application/zip" if file_format == "zip" else "application/octet-stream",
            )
        else:
            response = send_from_directory(COMMUNITY_FILES, product["file"], as_attachment=True)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, no-store"
    return response


create_tables()
