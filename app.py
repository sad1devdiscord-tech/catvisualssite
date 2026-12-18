import hmac
import hashlib
import os
import secrets
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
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
        database.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        columns = {row["name"] for row in database.execute("PRAGMA table_info(users)")}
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


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    with get_database() as database:
        user = database.execute("""
            SELECT id, username, email, description, balance_kopeks, created_at,
                   CASE WHEN lifetime_access = 1 OR subscription_ends_at > CURRENT_TIMESTAMP
                     THEN 1 ELSE 0 END AS has_client_access
            FROM users WHERE id = ?
        """, (user_id,)).fetchone()
        if user:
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


def check_csrf():
    supplied = request.form.get("csrf_token", "")
    expected = session.get("csrf_token", "")
    if not expected or not hmac.compare_digest(supplied, expected):
        abort(400, "Неверный токен формы. Обнови страницу и повтори попытку.")


def launcher_bearer_token():
    scheme, _, value = request.headers.get("Authorization", "").partition(" ")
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
            SELECT u.id, u.username, u.subscription_ends_at, u.lifetime_access,
                   CASE WHEN u.lifetime_access = 1 OR u.subscription_ends_at > CURRENT_TIMESTAMP
                     THEN 1 ELSE 0 END AS has_client_access
            FROM launcher_tokens AS t
            JOIN users AS u ON u.id = t.user_id
            WHERE t.token_hash = ? AND t.revoked_at IS NULL
              AND t.expires_at > CURRENT_TIMESTAMP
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


@app.get("/api/launcher/me")
def launcher_me():
    user = launcher_user()
    if user is None:
        return jsonify({"error": "Токен недействителен или истёк."}), 401
    response = jsonify({
        "user_id": user["id"],
        "username": user["username"],
        "access_active": bool(user["has_client_access"]),
        "lifetime_access": bool(user["lifetime_access"]),
        "subscription_ends_at": user["subscription_ends_at"],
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


@app.get("/")
def home():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    return render_template("dashboard.html", user=user)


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
        elif "@" not in email or len(email) > 254:
            flash("Укажи корректный адрес почты.")
        elif len(password) < 12:
            flash("Пароль должен содержать не менее 12 символов.")
        else:
            try:
                with get_database() as database:
                    database.execute(
                        "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                        (username, email, generate_password_hash(password)),
                    )
                flash("Аккаунт создан. Теперь войди.")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Такой ник или адрес почты уже используется.")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_database() as database:
            user = database.execute(
                "SELECT id, password_hash FROM users WHERE email = ?", (email,)
            ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            after_login = session.get("after_login")
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            csrf_token()
            return redirect(after_login or url_for("home"))
        flash("Неверная почта или пароль.")
    return render_template("login.html")


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/profile/edit", methods=["GET", "POST"])
def edit_profile():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "").strip()
        description = request.form.get("description", "").strip()
        if not 3 <= len(username) <= 24 or not username.replace("_", "").isalnum():
            flash("Ник: от 3 до 24 букв, цифр или знаков подчёркивания.")
        elif len(description) > 180:
            flash("Описание не должно быть длиннее 180 символов.")
        else:
            try:
                with get_database() as database:
                    database.execute(
                        "UPDATE users SET username = ?, description = ? WHERE id = ?",
                        (username, description, user["id"]),
                    )
                flash("Профиль сохранён.")
                return redirect(url_for("home"))
            except sqlite3.IntegrityError:
                flash("Этот ник уже занят.")
    return render_template("edit_profile.html", user=user)


@app.get("/topup")
def topup():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    return render_template("topup.html", user=user)


@app.get("/download")
def download_client():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    if not user["has_client_access"]:
        flash("Скачивание доступно после оплаты подписки.")
        return redirect(url_for("home"))
    flash("Лаунчер пока готовится. Ссылка для скачивания появится здесь позже.")
    return redirect(url_for("home"))


@app.get("/plans/<plan_slug>")
def plan_details(plan_slug):
    plan = PLAN_CATALOG.get(plan_slug)
    if plan is None:
        abort(404)
    return render_template("plan_details.html", plan=plan, user=current_user())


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
    else:
        flash("Выбрано {} ₽. Приём платежей пока не подключён; баланс не изменён.".format(amount))
    return redirect(url_for("topup"))


@app.post("/promo")
def redeem_promo():
    user, redirect_response = require_user()
    if redirect_response:
        return redirect_response
    check_csrf()
    code = request.form.get("code", "").strip().lower()
    if code != "newcatyear":
        flash("Промокод не найден.")
        return redirect(url_for("topup"))
    database = get_database()
    try:
        database.execute("BEGIN IMMEDIATE")
        database.execute(
            "INSERT INTO promo_redemptions (user_id, code, amount_kopeks) VALUES (?, ?, ?)",
            (user["id"], code, 15000),
        )
        database.execute(
            "UPDATE users SET balance_kopeks = balance_kopeks + 15000 WHERE id = ?",
            (user["id"],),
        )
        database.commit()
        flash("Промокод активирован: +150 ₽ на баланс.")
    except sqlite3.IntegrityError:
        database.rollback()
        flash("Ты уже использовал этот промокод.")
    finally:
        database.close()
    return redirect(url_for("topup"))


create_tables()
