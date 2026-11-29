import smtplib
from email.message import EmailMessage
from email.utils import make_msgid


def send_ticket(cfg, to, name, qr_path):
    """Send the QR ticket inline (cid:). Raises on any failure."""
    if not cfg.get("SMTP_USER") or not cfg.get("SMTP_PASS"):
        raise RuntimeError("SMTP_USER / SMTP_PASS not configured")
    cid = make_msgid(domain="ticket")
    msg = EmailMessage()
    msg["Subject"] = "Your event ticket"
    msg["From"] = cfg["SMTP_USER"]
    msg["To"] = to
    msg.set_content(f"Hi {name}, you are registered. Show the QR code attached to this email at check-in.")
    msg.add_alternative(
        f'<p>Hi {name}, you are registered.</p><p>Show this QR code at check-in:</p><img src="cid:{cid[1:-1]}" alt="Ticket QR code">',
        subtype="html",
    )
    with open(qr_path, "rb") as f:
        msg.get_payload()[1].add_related(f.read(), "image", "png", cid=cid, filename="ticket.png")
    with smtplib.SMTP_SSL(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=15) as s:
        s.login(cfg["SMTP_USER"], cfg["SMTP_PASS"])
        s.send_message(msg)
