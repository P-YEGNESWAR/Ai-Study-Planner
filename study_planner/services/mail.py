import secrets
import smtplib
from email.message import EmailMessage

from flask import current_app

def make_otp():
    return f"{secrets.randbelow(1000000):06d}"

def send_otp(email, otp):
    username = current_app.config.get("MAIL_USERNAME")
    password = current_app.config.get("MAIL_PASSWORD")
    sender = current_app.config.get("MAIL_FROM")

    if not username or not password:
        # mail not configured: show OTP in terminal for local testing
        print(f"[DEV OTP] {email} -> {otp}")
        return False

    msg = EmailMessage()
    msg["Subject"] = "Your AI Study Planner OTP"
    msg["From"] = sender
    msg["To"] = email
    msg.set_content(
        f"Your OTP is {otp}. It expires in 10 minutes.\n"
        "If you did not request this, ignore this email."
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
        server.login(username, password)
        server.send_message(msg)
    return True
