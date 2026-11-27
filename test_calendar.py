
from google_calendar import get_events

print("Connecting to Google Calendar...")

events = get_events(days=7)

print("\nYour upcoming events:\n")

for event in events:
    print("----------------------")
    print("Title:", event["summary"])
    print("Start:", event["start"])
    print("End:", event["end"])
    print("Location:", event["location"])

print("\nDone!")
