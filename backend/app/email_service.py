import os
import smtplib
import ssl
from email.message import EmailMessage


def send_code(email: str, code: str, minutes: int):
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    if not user or not password:
        raise OSError("Mail unavailable")
    message = EmailMessage()
    message["From"] = os.getenv("SMTP_FROM_EMAIL") or user
    message["To"] = email
    message["Subject"] = "Your HiiiFi verification code"
    message.set_content(f"Your HiiiFi code is {code}. It expires in {minutes} minutes. Do not share it.")
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ["SMTP_PORT"]), timeout=10) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(user, password.replace(" ", ""))
        smtp.send_message(message)
