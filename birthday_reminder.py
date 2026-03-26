#!/usr/bin/env python3
"""
Birthday Text Reminder

Reads birthdays from your Google Contacts and sends you an SMS
via Twilio when it's someone's birthday. Only contacts with a
birthday set will trigger a reminder — nothing is made up.

Usage:
    python birthday_reminder.py          # Check today and send reminders
    python birthday_reminder.py --dry-run # Preview without sending texts
"""

import argparse
import os
import sys
from datetime import date

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from twilio.rest import Client

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/contacts.readonly"]
TOKEN_PATH = os.path.join(os.path.dirname(__file__), "token.json")
CREDENTIALS_PATH = os.path.join(os.path.dirname(__file__), "credentials.json")


def get_google_credentials():
    """Authenticate with Google and return credentials."""
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                print(
                    "ERROR: credentials.json not found.\n"
                    "Download it from Google Cloud Console:\n"
                    "  1. Go to https://console.cloud.google.com/apis/credentials\n"
                    "  2. Create an OAuth 2.0 Client ID (Desktop app)\n"
                    "  3. Download the JSON and save it as credentials.json"
                )
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "w") as token_file:
            token_file.write(creds.to_json())

    return creds


def get_todays_birthdays(creds):
    """Fetch contacts from Google and return those whose birthday is today."""
    service = build("people", "v1", credentials=creds)

    birthdays_today = []
    next_page_token = None

    while True:
        results = (
            service.people()
            .connections()
            .list(
                resourceName="people/me",
                pageSize=200,
                personFields="names,birthdays",
                pageToken=next_page_token,
            )
            .execute()
        )

        connections = results.get("connections", [])
        today = date.today()

        for person in connections:
            birthdays = person.get("birthdays", [])
            names = person.get("names", [])

            if not birthdays or not names:
                continue

            name = names[0].get("displayName", "Someone")

            for bday in birthdays:
                bday_date = bday.get("date", {})
                month = bday_date.get("month")
                day = bday_date.get("day")

                if month and day and month == today.month and day == today.day:
                    birthdays_today.append(name)
                    break

        next_page_token = results.get("nextPageToken")
        if not next_page_token:
            break

    return birthdays_today


def send_sms(body):
    """Send an SMS using Twilio."""
    account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_number = os.environ.get("TWILIO_FROM_NUMBER")
    to_number = os.environ.get("YOUR_PHONE_NUMBER")

    missing = []
    if not account_sid:
        missing.append("TWILIO_ACCOUNT_SID")
    if not auth_token:
        missing.append("TWILIO_AUTH_TOKEN")
    if not from_number:
        missing.append("TWILIO_FROM_NUMBER")
    if not to_number:
        missing.append("YOUR_PHONE_NUMBER")

    if missing:
        print(f"ERROR: Missing environment variables: {', '.join(missing)}")
        print("Copy .env.example to .env and fill in your values.")
        sys.exit(1)

    client = Client(account_sid, auth_token)
    message = client.messages.create(
        body=body,
        from_=from_number,
        to=to_number,
    )
    return message.sid


def main():
    parser = argparse.ArgumentParser(description="Birthday text reminder")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview reminders without sending texts",
    )
    args = parser.parse_args()

    creds = get_google_credentials()
    birthdays = get_todays_birthdays(creds)

    if not birthdays:
        print("No birthdays today.")
        return

    for name in birthdays:
        message = f"It is {name}'s birthday!"
        if args.dry_run:
            print(f"[DRY RUN] Would send: {message}")
        else:
            sid = send_sms(message)
            print(f"Sent reminder for {name} (SID: {sid})")


if __name__ == "__main__":
    main()
