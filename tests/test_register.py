import sqlite3

GOOD = {"name": "Ada Lovelace", "email": "Ada@Example.com", "organization": "Analytical Co", "phone": "+63 912 345 6789"}


def rows(app):
    return sqlite3.connect(app.config["DATABASE"]).execute("SELECT name, email, organization, phone FROM attendees").fetchall()


def test_form_renders(client):
    r = client.get("/")
    assert r.status_code == 200
    for label in ("Full Name", "Email Address", "Organization", "Contact Number"):
        assert label in r.text


def test_valid_submission_saved(client, app):
    r = client.post("/", data=GOOD)
    assert r.status_code == 200 and "Ada Lovelace" in r.text
    assert rows(app) == [("Ada Lovelace", "ada@example.com", "Analytical Co", "+63 912 345 6789")]


def test_required_fields(client, app):
    r = client.post("/", data={})
    assert r.status_code == 400 and r.text.count("Required.") == 4
    assert rows(app) == []


def test_bad_email_and_phone(client, app):
    r = client.post("/", data={**GOOD, "email": "nope", "phone": "abc"})
    assert r.status_code == 400
    assert "valid email" in r.text and "valid contact" in r.text
    assert rows(app) == []


def test_duplicate_email_rejected(client, app):
    client.post("/", data=GOOD)
    r = client.post("/", data={**GOOD, "email": "ada@example.com", "name": "Other"})
    assert r.status_code == 400 and "already registered" in r.text
    assert len(rows(app)) == 1
