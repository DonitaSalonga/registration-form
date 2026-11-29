# Registration Form

Event registration with an emailed QR ticket and on-site check-in. Flask + SQLite.

## Setup

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest
```

## Configuration (environment variables)

| Variable | Purpose |
|---|---|
| `SMTP_USER` | Gmail address that sends tickets |
| `SMTP_PASS` | Gmail [app password](https://myaccount.google.com/apppasswords) (not your login password) |
| `STAFF_PASSWORD` | Shared password for the check-in page. Unset means nobody can log in |
| `SECRET_KEY` | Flask session secret. Set a long random value in production |
| `SMTP_HOST`, `SMTP_PORT` | Optional. Default `smtp.gmail.com`, `465` (SSL) |

## Run

```
export SMTP_USER=you@gmail.com SMTP_PASS=app-password STAFF_PASSWORD=choose-one SECRET_KEY=$(openssl rand -hex 32)
.venv/bin/flask --app app run
```

- Registration form: `http://127.0.0.1:5000/`
- Staff check-in: `http://127.0.0.1:5000/checkin` (redirects to `/login`)

## How it works

1. Attendee submits the form. Data is saved to `instance/app.db`.
2. A random token is stored and encoded as `qrcodes/<token>.png`.
3. The QR is emailed inline. If email fails, the registration is kept with `email_sent = 0`.
4. Staff scan the QR on `/checkin` (phone camera, or a USB barcode scanner typing into the input).
   First scan marks "Checked In". A repeat scan shows "Already checked in at <time>".

## Event day: HTTPS required

Phone browsers only allow camera access on HTTPS (or `localhost`). Host the app behind HTTPS
(for example a reverse proxy, or a tunnel such as `cloudflared`) before using phones as scanners.
A USB scanner works over plain HTTP.

## Manual verification (real inbox)

Set the SMTP variables, register with your own email, confirm the QR arrives inline,
log in at `/checkin`, scan it, and confirm "Checked In".
