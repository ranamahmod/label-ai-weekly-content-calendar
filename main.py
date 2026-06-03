"""
Label AI Weekly Content Calendar
Generates a 7-day social media content calendar and logs it to Google Sheets.
Sends a weekly summary email via Gmail API and runs on a Sunday schedule.
"""

from __future__ import annotations

import base64
import json
import os
from datetime import date, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

import anthropic
import gspread
import schedule
import time
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from google.oauth2.credentials import Credentials as OAuthCredentials
from googleapiclient.discovery import build

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GMAIL_SENDER = os.getenv("GMAIL_SENDER", "")
GMAIL_RECIPIENT = os.getenv("GMAIL_RECIPIENT", "")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")

MODEL = "claude-sonnet-4-6"
LOG_FILE = Path("weekly_calendar_log.json")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/gmail.send",
]

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ---------------------------------------------------------------------------
# Load profile
# ---------------------------------------------------------------------------


def load_client_profile(path: str = "client_profile.json") -> dict[str, Any]:
    """Load client profile from JSON file."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Claude generation
# ---------------------------------------------------------------------------


def build_calendar_prompt(profile: dict[str, Any]) -> str:
    """Build the prompt for generating a 7-day content calendar."""
    goals = "\n".join(f"- {g}" for g in profile.get("weekly_content_goals", []))
    platforms = ", ".join(profile.get("platforms", []))
    next_monday = date.today() + timedelta(days=(7 - date.today().weekday()))

    return (
        f"Create a 7-day social media content calendar starting {next_monday.isoformat()}.\n\n"
        f"Client niche: {profile['niche']}\n"
        f"Target audience: {profile['target_audience']}\n"
        f"Platforms: {platforms}\n"
        f"Brand tone: {profile['brand_tone']}\n"
        f"Weekly content goals:\n{goals}\n\n"
        "Return ONLY valid JSON — an array of 7 objects, one per day:\n"
        "[\n"
        "  {\n"
        '    "day": "Monday",\n'
        '    "date": "YYYY-MM-DD",\n'
        '    "topic": "...",\n'
        '    "angle": "...",\n'
        '    "platform": "Instagram",\n'
        '    "content_format": "Reel|Carousel|Static|Story",\n'
        '    "hook": "...",\n'
        '    "caption_draft": "...",\n'
        '    "hashtags": ["#tag1", "#tag2"],\n'
        '    "best_posting_time": "9:00 AM"\n'
        "  }\n"
        "]\n"
        "Do not include any text outside the JSON array."
    )


def generate_calendar(profile: dict[str, Any]) -> list[dict[str, Any]]:
    """Call Claude API and return a 7-day content calendar."""
    print("[Claude] Generating 7-day content calendar…")
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    system_prompt = (
        "You are a strategic social media content planner. "
        "Create content calendars that are engaging, platform-appropriate, "
        "and aligned with the client's brand goals. Always return valid JSON."
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        system=[
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": build_calendar_prompt(profile)}],
    )

    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    calendar: list[dict[str, Any]] = json.loads(raw)
    print(f"[Claude] Calendar generated — {len(calendar)} days.")
    return calendar


# ---------------------------------------------------------------------------
# Google Sheets
# ---------------------------------------------------------------------------


def get_sheet() -> gspread.Worksheet | None:
    """Return the first worksheet of the configured Google Sheet."""
    if not GOOGLE_SHEET_ID or not Path(GOOGLE_CREDENTIALS_FILE).exists():
        print("[Sheets] Skipping — credentials or Sheet ID missing.")
        return None

    creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
    gc = gspread.authorize(creds)
    sheet = gc.open_by_key(GOOGLE_SHEET_ID).sheet1

    existing = sheet.row_values(1)
    if not existing:
        sheet.append_row(
            [
                "Date", "Day", "Topic", "Angle", "Platform", "Format",
                "Hook", "Caption Draft", "Hashtags", "Best Time",
            ],
            value_input_option="RAW",
        )
    return sheet


def log_day_to_sheet(sheet: gspread.Worksheet | None, day_data: dict[str, Any]) -> None:
    """Append one calendar day row to the Google Sheet."""
    if sheet is None:
        return
    hashtags = " ".join(day_data.get("hashtags", []))
    sheet.append_row(
        [
            day_data.get("date", ""),
            day_data.get("day", ""),
            day_data.get("topic", ""),
            day_data.get("angle", ""),
            day_data.get("platform", ""),
            day_data.get("content_format", ""),
            day_data.get("hook", ""),
            day_data.get("caption_draft", ""),
            hashtags,
            day_data.get("best_posting_time", ""),
        ],
        value_input_option="RAW",
    )
    print(f"[Sheets] Logged {day_data.get('day')} row.")


# ---------------------------------------------------------------------------
# Gmail
# ---------------------------------------------------------------------------


def build_email_body(calendar: list[dict[str, Any]]) -> str:
    """Build a plain-text email summary of the weekly calendar."""
    lines = ["Weekly Content Calendar Summary\n", "=" * 40]
    for day in calendar:
        lines.append(
            f"\n{day.get('day')} — {day.get('date')}\n"
            f"Platform: {day.get('platform')} | Format: {day.get('content_format')}\n"
            f"Topic: {day.get('topic')}\n"
            f"Hook: {day.get('hook')}\n"
            f"Best time: {day.get('best_posting_time')}\n"
        )
    return "\n".join(lines)


def send_email(calendar: list[dict[str, Any]]) -> None:
    """Send the calendar summary via Gmail API."""
    if not GMAIL_SENDER or not GMAIL_RECIPIENT:
        print("[Gmail] GMAIL_SENDER or GMAIL_RECIPIENT not set — skipping email.")
        return
    if not Path(GOOGLE_CREDENTIALS_FILE).exists():
        print("[Gmail] Credentials file missing — skipping email.")
        return

    print("[Gmail] Sending calendar email…")
    creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
    service = build("gmail", "v1", credentials=creds)

    msg = MIMEMultipart()
    msg["From"] = GMAIL_SENDER
    msg["To"] = GMAIL_RECIPIENT
    msg["Subject"] = f"Weekly Content Calendar — {date.today().isoformat()}"
    msg.attach(MIMEText(build_email_body(calendar), "plain"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(userId="me", body={"raw": raw}).execute()
    print("[Gmail] Email sent.")


# ---------------------------------------------------------------------------
# Local log
# ---------------------------------------------------------------------------


def append_local_log(calendar: list[dict[str, Any]]) -> None:
    """Append the calendar to the local JSON log."""
    existing: list[dict[str, Any]] = []
    if LOG_FILE.exists():
        with open(LOG_FILE, "r", encoding="utf-8") as fh:
            existing = json.load(fh)
    existing.append(
        {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "calendar": calendar,
        }
    )
    with open(LOG_FILE, "w", encoding="utf-8") as fh:
        json.dump(existing, fh, indent=2, ensure_ascii=False)
    print(f"[Log] Saved to {LOG_FILE}.")


# ---------------------------------------------------------------------------
# Core job
# ---------------------------------------------------------------------------


def run_job() -> None:
    """Main job: generate calendar, log, and send email."""
    print("\n=== Label AI Weekly Content Calendar ===")
    print(f"[Start] {datetime.utcnow().isoformat()}Z\n")

    profile = load_client_profile()
    print(f"[Config] Niche: {profile['niche']}")
    print(f"[Config] Platforms: {', '.join(profile['platforms'])}\n")

    calendar = generate_calendar(profile)

    sheet = get_sheet()
    for day_data in calendar:
        print(f"[Processing] {day_data.get('day')} — {day_data.get('topic')}")
        log_day_to_sheet(sheet, day_data)

    send_email(calendar)
    append_local_log(calendar)

    print("\n[Done] Weekly content calendar complete.")


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------


def main() -> None:
    """Schedule the job to run every Sunday at 8:00 AM, or run immediately."""
    import sys

    if "--now" in sys.argv:
        run_job()
        return

    print("[Scheduler] Running every Sunday at 08:00 AM.")
    print("[Scheduler] Pass --now to run immediately.")
    schedule.every().sunday.at("08:00").do(run_job)

    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
