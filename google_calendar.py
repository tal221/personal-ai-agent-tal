
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/calendar.events"
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_FILE = os.path.join(BASE_DIR, "credentials.json")
TOKEN_FILE = os.path.join(BASE_DIR, "token.json")

TIMEZONE = "Asia/Jerusalem"


def get_calendar_service():

    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(
            TOKEN_FILE, SCOPES
        )

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())

    if not creds or not creds.valid:

        flow = InstalledAppFlow.from_client_secrets_file(
            CREDENTIALS_FILE, SCOPES
        )

        creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def get_events(days=1):

    service = get_calendar_service()

    tz = ZoneInfo(TIMEZONE)

    now = datetime.now(tz)
    end = now + timedelta(days=days)

    events = service.events().list(
        calendarId="primary",
        timeMin=now.isoformat(),
        timeMax=end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=50
    ).execute()

    results = []

    for event in events.get("items", []):

        results.append({
            "id": event["id"],
            "summary": event.get("summary", "ללא כותרת"),
            "start": event["start"].get("dateTime", event["start"].get("date")),
            "end": event["end"].get("dateTime", event["end"].get("date")),
            "location": event.get("location", ""),
            "description": event.get("description", "")
        })

    return results


def create_event(summary, start, end, description="", attendees=None):

    service = get_calendar_service()

    event = {
        "summary": summary,
        "description": description,
        "start": {
            "dateTime": start,
            "timeZone": TIMEZONE
        },
        "end": {
            "dateTime": end,
            "timeZone": TIMEZONE
        }
    }

    if attendees:
        # attendees can be a list of strings (emails) or dicts with 'email'
        formatted_attendees = []
        for attendee in attendees:
            if isinstance(attendee, str):
                formatted_attendees.append({"email": attendee.strip()})
            elif isinstance(attendee, dict) and "email" in attendee:
                formatted_attendees.append({"email": attendee["email"].strip()})
        if formatted_attendees:
            event["attendees"] = formatted_attendees

    created = service.events().insert(
        calendarId="primary",
        body=event,
        sendUpdates="all"
    ).execute()

    return {
        "status": "created",
        "id": created["id"],
        "link": created.get("htmlLink")
    }


def delete_event(event_id):

    service = get_calendar_service()

    service.events().delete(
        calendarId="primary",
        eventId=event_id,
        sendUpdates="all"
    ).execute()

    return {
        "status": "deleted",
        "id": event_id
    }


def update_event(event_id, summary=None, start=None, end=None, description=None, attendees=None):

    service = get_calendar_service()

    event = service.events().get(calendarId="primary", eventId=event_id).execute()

    if summary is not None:
        event["summary"] = summary
    if description is not None:
        event["description"] = description
    if start is not None:
        event["start"] = {
            "dateTime": start,
            "timeZone": TIMEZONE
        }
    if end is not None:
        event["end"] = {
            "dateTime": end,
            "timeZone": TIMEZONE
        }
    if attendees is not None:
        formatted_attendees = []
        for attendee in attendees:
            if isinstance(attendee, str):
                formatted_attendees.append({"email": attendee.strip()})
            elif isinstance(attendee, dict) and "email" in attendee:
                formatted_attendees.append({"email": attendee["email"].strip()})
        event["attendees"] = formatted_attendees

    updated = service.events().update(
        calendarId="primary",
        eventId=event_id,
        body=event,
        sendUpdates="all"
    ).execute()

    return {
        "status": "updated",
        "id": updated["id"],
        "link": updated.get("htmlLink")
    }

