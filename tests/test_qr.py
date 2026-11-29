import os
import sqlite3

from tests.test_register import GOOD


def tokens(app):
    return [r[0] for r in sqlite3.connect(app.config["DATABASE"]).execute("SELECT token FROM attendees")]


def test_qr_png_created_per_registration(client, app):
    client.post("/", data=GOOD)
    (token,) = tokens(app)
    path = os.path.join(app.config["QR_DIR"], f"{token}.png")
    assert open(path, "rb").read(8) == b"\x89PNG\r\n\x1a\n"


def test_tokens_unique(client, app):
    client.post("/", data=GOOD)
    client.post("/", data={**GOOD, "email": "b@example.com"})
    t = tokens(app)
    assert len(set(t)) == 2 and all(len(x) >= 20 for x in t)
    assert len(os.listdir(app.config["QR_DIR"])) == 2


def test_no_qr_for_rejected_registration(client, app):
    client.post("/", data={})
    assert os.listdir(app.config["QR_DIR"]) == []
