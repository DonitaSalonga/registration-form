import sqlite3
from email import message_from_bytes

import mailer
from tests.test_register import GOOD


class FakeSMTP:
    sent = []
    fail = False

    def __init__(self, host, port, timeout=None):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def login(self, user, pw):
        if FakeSMTP.fail:
            raise OSError("smtp down")

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


def setup_smtp(monkeypatch, app, fail=False):
    FakeSMTP.sent, FakeSMTP.fail = [], fail
    monkeypatch.setattr(mailer.smtplib, "SMTP_SSL", FakeSMTP)
    app.config.update(SMTP_USER="me@gmail.com", SMTP_PASS="pw")


def flag(app):
    return sqlite3.connect(app.config["DATABASE"]).execute("SELECT email_sent FROM attendees").fetchall()


def test_email_sent_with_inline_qr(client, app, monkeypatch):
    setup_smtp(monkeypatch, app)
    r = client.post("/", data=GOOD)
    assert "sent to your email" in r.text
    (msg,) = FakeSMTP.sent
    assert msg["To"] == "ada@example.com"
    parsed = message_from_bytes(msg.as_bytes())
    parts = {p.get_content_type(): p for p in parsed.walk()}
    assert "image/png" in parts and "text/html" in parts
    cid = parts["image/png"]["Content-ID"].strip("<>")
    assert f"cid:{cid}" in parts["text/html"].get_payload(decode=True).decode()
    assert flag(app) == [(1,)]


def test_email_failure_keeps_registration(client, app, monkeypatch):
    setup_smtp(monkeypatch, app, fail=True)
    r = client.post("/", data=GOOD)
    assert r.status_code == 200 and "could not email" in r.text
    assert flag(app) == [(0,)]


def test_missing_smtp_config_keeps_registration(client, app):
    r = client.post("/", data=GOOD)
    assert "could not email" in r.text and flag(app) == [(0,)]
