import sqlite3


def test_schema_created(app):
    cols = {r[1] for r in sqlite3.connect(app.config["DATABASE"]).execute("PRAGMA table_info(attendees)")}
    assert {"name", "email", "organization", "phone", "token", "email_sent", "checked_in_at"} <= cols
