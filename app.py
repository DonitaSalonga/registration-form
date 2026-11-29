import hmac
import os
import re
import secrets
import sqlite3
from datetime import datetime, timezone

import qrcode
from flask import Flask, g, jsonify, redirect, render_template, request, session, url_for

import mailer

SCHEMA = """
CREATE TABLE IF NOT EXISTS attendees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    organization TEXT NOT NULL,
    phone TEXT NOT NULL,
    token TEXT UNIQUE,
    email_sent INTEGER NOT NULL DEFAULT 0,
    checked_in_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(g.app_db_path)
        g.db.row_factory = sqlite3.Row
    return g.db


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,20}$")
FIELDS = ("name", "email", "organization", "phone")


def validate(form):
    errors = {f: "Required." for f in FIELDS if not form[f]}
    if "email" not in errors and not EMAIL_RE.match(form["email"]):
        errors["email"] = "Enter a valid email address."
    if "phone" not in errors and not PHONE_RE.match(form["phone"]):
        errors["phone"] = "Enter a valid contact number."
    return errors


def make_qr(token, qr_dir):
    path = os.path.join(qr_dir, f"{token}.png")
    qrcode.make(token).save(path)
    return path


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE=os.path.join(app.instance_path, "app.db"),
        QR_DIR=os.path.join(os.path.dirname(os.path.abspath(__file__)), "qrcodes"),
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev"),
        STAFF_PASSWORD=os.environ.get("STAFF_PASSWORD"),
        SMTP_HOST=os.environ.get("SMTP_HOST", "smtp.gmail.com"),
        SMTP_PORT=int(os.environ.get("SMTP_PORT", "465")),
        SMTP_USER=os.environ.get("SMTP_USER"),
        SMTP_PASS=os.environ.get("SMTP_PASS"),
    )
    if config:
        app.config.update(config)
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    os.makedirs(app.config["QR_DIR"], exist_ok=True)

    @app.before_request
    def _bind_db_path():
        g.app_db_path = app.config["DATABASE"]

    @app.teardown_appcontext
    def _close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.route("/", methods=["GET", "POST"])
    def register():
        if request.method == "GET":
            return render_template("register.html", form={}, errors={})
        form = {f: request.form.get(f, "").strip() for f in FIELDS}
        form["email"] = form["email"].lower()
        errors = validate(form)
        token = secrets.token_urlsafe(16)
        if not errors:
            try:
                with get_db() as db:
                    db.execute(
                        "INSERT INTO attendees (name, email, organization, phone, token) VALUES (?, ?, ?, ?, ?)",
                        [form[f] for f in FIELDS] + [token],
                    )
            except sqlite3.IntegrityError:
                errors["email"] = "This email is already registered."
            else:
                qr_path = make_qr(token, app.config["QR_DIR"])
        if errors:
            return render_template("register.html", form=form, errors=errors), 400
        email_sent = False
        try:
            mailer.send_ticket(app.config, form["email"], form["name"], qr_path)
            with get_db() as db:
                db.execute("UPDATE attendees SET email_sent = 1 WHERE token = ?", [token])
            email_sent = True
        except Exception:
            app.logger.exception("ticket email failed for %s", form["email"])
        return render_template("thanks.html", name=form["name"], email_sent=email_sent)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            expected = app.config["STAFF_PASSWORD"]
            given = request.form.get("password", "")
            # unset password denies everyone
            if expected and hmac.compare_digest(given.encode(), expected.encode()):
                session["staff"] = True
                return redirect(url_for("checkin_page"))
            error = "Wrong password."
        return render_template("login.html", error=error), (401 if error else 200)

    @app.route("/checkin")
    def checkin_page():
        if not session.get("staff"):
            return redirect(url_for("login"))
        return "Check-in scanner coming in step 4.2", 200

    @app.route("/api/checkin", methods=["POST"])
    def api_checkin():
        if not session.get("staff"):
            return jsonify(status="unauthorized"), 401
        token = (request.get_json(silent=True) or {}).get("token", "")
        token = token.strip() if isinstance(token, str) else ""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        with get_db() as db:
            row = db.execute("SELECT name FROM attendees WHERE token = ?", [token]).fetchone()
            if not token or row is None:
                return jsonify(status="not_found"), 404
            done = db.execute(
                "UPDATE attendees SET checked_in_at = ? WHERE token = ? AND checked_in_at IS NULL", [now, token]
            ).rowcount
            if done:
                return jsonify(status="checked_in", name=row["name"], at=now)
            at = db.execute("SELECT checked_in_at FROM attendees WHERE token = ?", [token]).fetchone()[0]
        return jsonify(status="already_checked_in", name=row["name"], at=at)

    with sqlite3.connect(app.config["DATABASE"]) as conn:
        conn.executescript(SCHEMA)
    return app
