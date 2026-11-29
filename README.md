<p align="center">
  <img src="docs/assets/logo.png" alt="Event Registration logo: a ticket with a check mark" width="200">
</p>

<h1 align="center">Event Registration</h1>

<p align="center"><b>Register once. Get a QR ticket by email. Scan it at the door.</b><br>
A small web app for event sign-up and on-site check-in.</p>

<p align="center">
  <a href="#getting-started"><b>Run it locally</b></a> ·
  <a href="#screenshots"><b>Screenshots</b></a>
</p>

## Screenshots

<p align="center">
  <img src="docs/assets/form.png" alt="Registration form with Full Name, Email Address, Organization and Contact Number" width="800"><br>
  <sub>The registration form attendees fill in.</sub>
</p>

<p align="center">
  <img src="docs/assets/errors.png" alt="Registration form showing inline validation errors" width="800"><br>
  <sub>Invalid or missing fields are flagged inline, and nothing is saved until every field is valid.</sub>
</p>

<p align="center">
  <img src="docs/assets/email.png" alt="Ticket email with the QR code embedded" width="420"><br>
  <sub>The ticket email, rendered from the template with demo data. The QR code is embedded in the message.</sub>
</p>

<p align="center">
  <img src="docs/assets/login.png" alt="Staff login page" width="800"><br>
  <sub>Check-in is behind a shared staff password.</sub>
</p>

<p align="center">
  <img src="docs/assets/checkin.png" alt="Check-in scanner page showing Checked In" width="800"><br>
  <sub>The check-in page. The camera area is a placeholder in this screenshot, since it cannot show a live camera.</sub>
</p>

## Overview

**Event Registration** is a web app that handles an event's attendance from sign-up to the door. It was built from a four-part brief: a registration form, a QR-code generator tied to a database, automatic email delivery of the ticket, and an on-site check-in scanner.

It has two sides:

- A **registration form** where attendees enter their details and receive a QR-code ticket by email.
- A **staff check-in page** where organizers scan each ticket and mark the attendee as checked in.

Each ticket carries a random token, never the attendee's email, so a ticket cannot be forged from a known address.

## What it does

- **Collects attendee details:** Full Name, Email Address, Organization and Contact Number. All four are required.
- **Validates input:** checks the email and phone formats and rejects a second registration with the same email.
- **Saves to a database:** every registration is stored in SQLite.
- **Generates a unique QR code:** each attendee gets a random token and a QR image saved to `qrcodes/<token>.png`.
- **Emails the ticket:** sends the QR code inline in the message through Gmail SMTP.
- **Survives email failure:** if sending fails, the registration is kept and flagged `email_sent = 0`, and the attendee sees a clear message.
- **Checks people in:** staff scan the QR with a device camera, or type or paste the token (a USB barcode scanner types it for you).
- **Catches repeat scans:** the first scan marks "Checked In" with a time. A second scan shows "Already checked in at ...". An unknown ticket is rejected.
- **Protects check-in:** staff sign in with a shared password before they can scan.

## Why use it

- **No third-party form tool.** The form, database, QR codes, email and check-in all live in one small repo that you run yourself.
- **Tickets cannot be guessed.** The QR holds a random token from `secrets.token_urlsafe(16)`, not an email or a sequential number.
- **No registration is lost.** The attendee is saved before the email is sent, so a mail problem never costs a sign-up.
- **Works at the door.** Use a phone camera, or a cheap USB barcode scanner with no camera at all.
- **Free to run.** It needs only Python and a Gmail account, with SQLite for storage.

## How it works

1. The **attendee** opens the form, fills in their details and submits.
2. The **app** validates the input, saves the attendee to SQLite and creates a random ticket token.
3. The app turns the token into a **QR image** and saves it to `qrcodes/`.
4. The app **emails** the QR image to the attendee through Gmail SMTP and records whether the email was sent.
5. At the event, **staff** log in to the check-in page and scan the ticket. The app looks up the token and marks the attendee as checked in.

### Architecture

```mermaid
flowchart LR
    A[Attendee] -->|submits form| F[Flask app]
    F -->|saves attendee + token| D[(SQLite)]
    F -->|creates QR from token| Q[qrcodes/ PNG]
    F -->|sends ticket inline| M[Gmail SMTP]
    M -->|QR in inbox| A
    S[Staff] -->|logs in, scans QR or token| F
    F -->|marks checked_in_at| D
```

## Tech stack

| Part | Built with |
| --- | --- |
| Web app | [Flask](https://flask.palletsprojects.com), Jinja templates, plain CSS |
| Database | SQLite (`attendees` table with a unique email and unique token) |
| QR codes | [`qrcode`](https://pypi.org/project/qrcode/) with Pillow |
| Email | Python `smtplib` over Gmail SMTP (SSL), with the QR sent as an inline `cid:` image |
| Check-in scanner | [html5-qrcode](https://github.com/mebjas/html5-qrcode) 2.3.8, loaded from unpkg, plus a text input for USB scanners |
| Design | Outfit font from Google Fonts, soft gradient background, indigo accents |
| Testing | pytest, with a mocked SMTP server |

## Links

| | |
| --- | --- |
| **Registration form** | `http://127.0.0.1:5000/` after you start the app |
| **Staff check-in** | `http://127.0.0.1:5000/checkin` (redirects to `/login`) |
| **Tests** | `.venv/bin/pytest` (17 tests) |

## Getting started

### Set up

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest
```

### Configuration (environment variables)

| Variable | Purpose |
| --- | --- |
| `SMTP_USER` | Gmail address that sends tickets |
| `SMTP_PASS` | Gmail [app password](https://myaccount.google.com/apppasswords), not your login password |
| `STAFF_PASSWORD` | Shared password for the check-in page. If unset, nobody can log in |
| `SECRET_KEY` | Flask session secret. Set a long random value; the default `dev` is not safe |
| `SMTP_HOST`, `SMTP_PORT` | Optional. Default `smtp.gmail.com` and `465` (SSL) |

### For organizers

1. Set the environment variables and start the app:

   ```
   export SMTP_USER=you@gmail.com SMTP_PASS=app-password STAFF_PASSWORD=choose-one SECRET_KEY=$(openssl rand -hex 32)
   .venv/bin/flask --app app run
   ```

   On macOS, port 5000 may already be used by AirPlay Receiver. If `localhost:5000` returns 403, add `-p 5050` and use that port instead.

2. Share the registration form link with attendees.
3. On event day, open `/checkin`, sign in with the staff password and scan each ticket.
4. To see everyone who registered, run:

   ```
   sqlite3 instance/app.db "select name,email,organization,checked_in_at from attendees"
   ```

### For attendees

1. Open the registration form and fill in your name, email, organization and contact number.
2. Submit the form. A QR-code ticket arrives in your inbox.
3. Show the QR code at the door, on your phone or printed, to be checked in.

### Verify it with a real inbox

Set the SMTP variables, register with your own email, confirm the QR arrives inline, log in at `/checkin`, scan it and confirm "Checked In".

## Known limitations

- **Not hosted.** The app runs only where you start it. Phone browsers allow camera access only over HTTPS (or `localhost`), so serve it behind HTTPS (a reverse proxy or a tunnel such as `cloudflared`) before using phones as scanners. A USB scanner works over plain HTTP.
- **Real email and phone-camera scanning are untested.** The tests use a fake mail server, and the camera scanner was not tried in a real browser.
- **Gmail only, and synchronous.** Sending happens during the form submit, so a slow mail server slows the page. A failed email is flagged `email_sent = 0`, but there is no screen or button to resend it.
- **One shared staff password.** There are no individual staff accounts, and no rate limiting on login.
- **No CSRF protection** on the forms.
- **No admin screen.** Listing or exporting attendees is done with a SQLite query, and there is no way to edit or cancel a registration.
- **Sized for one event** of about 500 attendees or fewer, on one SQLite database and a few check-in devices.
- **Development server.** `flask run` is not a production server. Use a WSGI server such as gunicorn for real use.
- **QR images are stored on disk** in `qrcodes/` without encryption. Anyone with access to that folder can read every ticket.
- **The camera scanner needs internet** to load `html5-qrcode` from unpkg. Offline, use the text input.
