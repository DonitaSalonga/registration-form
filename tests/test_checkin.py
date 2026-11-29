import sqlite3

from tests.test_register import GOOD


def token_of(app):
    return sqlite3.connect(app.config["DATABASE"]).execute("SELECT token FROM attendees").fetchone()[0]


def login(client, app, pw="secret"):
    app.config["STAFF_PASSWORD"] = "secret"
    return client.post("/login", data={"password": pw})


def scan(client, token):
    return client.post("/api/checkin", json={"token": token})


def test_api_requires_login(client, app):
    client.post("/", data=GOOD)
    assert scan(client, token_of(app)).status_code == 401


def test_wrong_and_unset_password(client, app):
    assert login(client, app, "bad").status_code == 401
    app.config["STAFF_PASSWORD"] = None
    assert client.post("/login", data={"password": ""}).status_code == 401
    assert client.get("/checkin").status_code == 302


def test_checkin_then_duplicate(client, app):
    client.post("/", data=GOOD)
    t = token_of(app)
    assert login(client, app).status_code == 302
    first = scan(client, t).get_json()
    assert first["status"] == "checked_in" and first["name"] == "Ada Lovelace"
    second = scan(client, f" {t}\n").get_json()
    assert second["status"] == "already_checked_in" and second["at"] == first["at"]


def test_unknown_or_empty_token(client, app):
    login(client, app)
    assert scan(client, "nope").status_code == 404
    assert scan(client, "").status_code == 404
    assert client.post("/api/checkin", data="junk").status_code == 404


def test_scanner_page_gated_then_served(client, app):
    assert client.get("/checkin").status_code == 302
    login(client, app)
    r = client.get("/checkin")
    assert r.status_code == 200 and "html5-qrcode" in r.text and 'id="token"' in r.text
