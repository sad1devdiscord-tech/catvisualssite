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
            CREATE TABLE IF NOT EXISTS launcher_login_attempts (
                identifier TEXT PRIMARY KEY,
                failures INTEGER NOT NULL,
                window_start TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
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


@app.post("/api/launcher/login")
def launcher_login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Ожидается JSON с email и password."}), 400
    email = str(payload.get("email", "")).strip().lower()
    password = payload.get("password", "")
    if not isinstance(password, str) or not email or len(email) > 254 or len(password) > 1024:
        return jsonify({"error": "Неверная почта или пароль."}), 400

    identifier = hashlib.sha256((request.remote_addr or "unknown").encode("utf-8") + b"|" + email.encode("utf-8")).hexdigest()
    with get_database() as database:
        attempts = database.execute("""
            SELECT failures FROM launcher_login_attempts
            WHERE identifier = ? AND window_start > datetime('now', '-15 minutes')
        """, (identifier,)).fetchone()
        if attempts and attempts["failures"] >= 8:
            response = jsonify({"error": "Слишком много попыток. Попробуй через 15 минут."})
            response.headers["Retry-After"] = "900"
            return response, 429
        user = database.execute(
            "SELECT id, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            if attempts:
                database.execute("UPDATE launcher_login_attempts SET failures = failures + 1 WHERE identifier = ?", (identifier,))
            else:
                database.execute("INSERT OR REPLACE INTO launcher_login_attempts (identifier, failures, window_start) VALUES (?, 1, CURRENT_TIMESTAMP)", (identifier,))
            return jsonify({"error": "Неверная почта или пароль."}), 401

        database.execute("DELETE FROM launcher_login_attempts WHERE identifier = ?", (identifier,))
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        expires_at = (datetime.utcnow() + timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
        database.execute(
            "INSERT INTO launcher_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
            (user["id"], token_hash, expires_at),
        )
    response = jsonify({"token": token, "token_type": "Bearer", "expires_at": expires_at})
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
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            csrf_token()
            return redirect(url_for("home"))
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
