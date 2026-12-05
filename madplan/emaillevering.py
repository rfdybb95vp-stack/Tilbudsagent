import os
import ssl
import smtplib
import argparse
from pathlib import Path
from email.message import EmailMessage

AFSENDER = "2300dian@gmail.com"
MODTAGER = "philip_cesc@hotmail.com"

def send_email(emne, tekst):
    password = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "")
    besked = EmailMessage()
    besked["From"] = AFSENDER
    besked["To"] = MODTAGER
    besked["Subject"] = emne
    besked.set_content(tekst)

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        context=ssl.create_default_context(),
        timeout=30
    ) as server:
        server.login(AFSENDER, password)
        afvist = server.send_message(besked)
        if afvist:
            raise RuntimeError("Modtager afvist")

    print("SUCCESS: E-mail accepteret af Gmail")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        send_email(
            "Tilbudsagent - Testmail",
            "Din Tilbudsagent kan nu sende e-mails direkte fra skyen.\n\n"
            "Din Mac behøver ikke være tændt.\n\n"
            "Dette er en testmail. Ingen Prej API-kald er anvendt."
        )
        return

    raise SystemExit(
        "Automatisk madplanslevering afventer kvalitetssikring."
    )

if __name__ == "__main__":
    main()
