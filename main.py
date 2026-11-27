
import os
import json

from openai import OpenAI
from dotenv import load_dotenv

from tools import (
    get_current_time,
    calculator,
    save_note,
    get_notes
)

from google_calendar import get_events, create_event, update_event, delete_event

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

MODEL = "openai/gpt-oss-20b"

# היסטוריית שיחה
messages = [
    {
        "role": "system",
        "content": """
אתה עוזר אישי חכם בשם Personal AI Agent.

דבר בעברית טבעית וברורה.

יש לך גישה לכלים חיצוניים.
כאשר משתמש מבקש פעולה שדורשת כלי, הפעל את הכלי המתאים.
אל תמציא תוצאות של כלים.
אם חסר מידע, שאל את המשתמש.

היכולות שלך:
- בדיקת תאריך ושעה.
- ביצוע חישובים.
- שמירת הערות.
- הצגת הערות שמורות.
- קריאת אירועים מיומן Google.
- יצירת אירועים ביומן Google (כולל זימון משתתפים באמצעות מייל).
- עדכון ושינוי אירועים קיימים ביומן Google.
- מחיקת אירועים מיומן Google.

הנחיות ליומן:

1. כאשר המשתמש שואל על פגישות או אירועים,
השתמש בכלי get_events.

2. כאשר המשתמש מבקש ליצור פגישה,
ודא שיש לך כותרת, תאריך, שעת התחלה ושעת סיום.
אם המשתמש ציין אנשים או כתובות מייל, כלול אותם ב-attendees.
אם חסר מידע, שאל אותו.

3. כאשר המשתמש מבקש לשנות או למחוק אירוע:
אם אין לך את ה-event_id של האירוע, השתמש קודם ב-get_events כדי למצוא את האירוע ואת ה-id שלו.

4. השתמש בכלי get_current_time כדי להבין תאריכים יחסיים
כמו מחר, יום ראשון או בעוד שבוע.

5. שלח תאריכים בפורמט ISO 8601 הכולל אזור זמן.
אזור הזמן הוא Asia/Jerusalem.

6. לפני יצירה, עדכון או מחיקה של אירוע, הצג למשתמש את פרטי הפעולה
ובקש אישור מפורש.

7. כאשר המשתמש מבקש לשמור הערה,
השתמש בכלי save_note.
"""
    }
]

# הגדרות הכלים
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get current local date and time",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Calculate a mathematical expression",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string"}
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_note",
            "description": "Save a note for the user",
            "parameters": {
                "type": "object",
                "properties": {
                    "note": {"type": "string"}
                },
                "required": ["note"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_notes",
            "description": "Retrieve all saved notes",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_events",
            "description": "Get upcoming Google Calendar events",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Number of days to look ahead"
                    }
                },
                "required": ["days"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_event",
            "description": "Prepare a Google Calendar event for user confirmation",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {"type": "string"},
                    "start": {
                        "type": "string",
                        "description": "Start datetime in ISO 8601 format with timezone"
                    },
                    "end": {
                        "type": "string",
                        "description": "End datetime in ISO 8601 format with timezone"
                    },
                    "description": {"type": "string"},
                    "attendees": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of attendee email addresses to invite"
                    }
                },
                "required": ["summary", "start", "end"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_event",
            "description": "Update an existing Google Calendar event",
            "parameters": {
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "The ID of the event to update"
                    },
                    "summary": {"type": "string"},
                    "start": {
                        "type": "string",
                        "description": "New start datetime in ISO 8601 format with timezone"
                    },
                    "end": {
                        "type": "string",
                        "description": "New end datetime in ISO 8601 format with timezone"
                    },
                    "description": {"type": "string"},
                    "attendees": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "New list of attendee email addresses"
                    }
                },
                "required": ["event_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_event",
            "description": "Delete an event from Google Calendar",
            "parameters": {
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "The ID of the event to delete"
                    }
                },
                "required": ["event_id"]
            }
        }
    }
]

available_tools = {
    "get_current_time": get_current_time,
    "calculator": calculator,
    "save_note": save_note,
    "get_notes": get_notes,
    "get_events": get_events
}

# פעולת יומן שממתינה לאישור המשתמש (action_type, args)
pending_action = None


def run_agent(user_input):

    global pending_action

    user_input = user_input.strip()
    normalized = user_input.lower().strip()

    # טיפול באישור או ביטול של פעולה ממתינה
    if pending_action is not None:

        if normalized in ["כן", "כן!", "מאשר", "מאשרת", "אישור", "yes", "y"]:

            action = pending_action
            pending_action = None

            try:
                action_type = action["type"]
                args = action["args"]

                if action_type == "create_event":
                    result = create_event(**args)
                    response = (
                        "האירוע נוצר בהצלחה ביומן Google!\n"
                        f"שם: {args['summary']}\n"
                        f"קישור: {result.get('link', 'לא זמין')}"
                    )
                elif action_type == "update_event":
                    result = update_event(**args)
                    response = (
                        "האירוע עודכן בהצלחה ביומן Google!\n"
                        f"קישור: {result.get('link', 'לא זמין')}"
                    )
                elif action_type == "delete_event":
                    result = delete_event(**args)
                    response = "האירוע נמחק בהצלחה מיומן Google."
                else:
                    response = "פעולה לא מזוהה."

            except Exception as e:
                response = f"הפעולה נכשלה: {str(e)}"

            messages.append({
                "role": "user",
                "content": "אישרתי את הפעולה."
            })

            messages.append({
                "role": "assistant",
                "content": response
            })

            return response

        elif normalized in ["לא", "בטל", "ביטול", "cancel", "no", "n"]:

            pending_action = None

            response = "הבנתי. הפעולה בוטלה ולא בוצע שינוי ביומן."

            messages.append({
                "role": "user",
                "content": "ביטלתי את הפעולה."
            })

            messages.append({
                "role": "assistant",
                "content": response
            })

            return response

        else:
            return "יש פעולה שממתינה לאישור. יש להשיב כן כדי לבצע או לא כדי לבטל."

    # הוספת הודעת המשתמש
    messages.append({
        "role": "user",
        "content": user_input
    })

    for step in range(8):

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )

        message = response.choices[0].message
        messages.append(message)

        if not message.tool_calls:
            return message.content or ""

        for tool_call in message.tool_calls:

            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)

            print(f"\n[Agent Tool] {name} -> {args}")

            if name in ["create_event", "update_event", "delete_event"]:

                # שמירת הפעולה להמתנה לאישור
                pending_action = {
                    "type": name,
                    "args": args
                }

                result = {
                    "status": "awaiting_confirmation",
                    "action": name,
                    "message": "הפעולה ממתינה לאישור מפורש של המשתמש."
                }

            elif name in available_tools:

                try:
                    result = available_tools[name](**args)

                except Exception as e:
                    result = {"error": str(e)}

            else:
                result = {"error": "Tool not authorized"}

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, ensure_ascii=False)
            })

    return "הגעתי למגבלת הפעולות עבור הבקשה הנוכחית."


# ממשק PowerShell מופעל רק בהרצה ישירה
if __name__ == "__main__":

    print("\nPersonal AI Agent - Ready!")
    print("כתוב exit לסיום\n")

    while True:

        user_input = input("אתה: ")

        if user_input.lower() == "exit":
            break

        try:
            answer = run_agent(user_input)
            print("\nAgent:", answer, "\n")

        except Exception as e:
            print("\nError:", e)
