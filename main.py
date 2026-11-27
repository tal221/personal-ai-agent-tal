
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

from google_calendar import get_events, create_event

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
- יצירת אירועים ביומן Google.

הנחיות ליומן:

1. כאשר המשתמש שואל על פגישות או אירועים,
השתמש בכלי get_events.

2. כאשר המשתמש מבקש ליצור פגישה,
ודא שיש לך כותרת, תאריך, שעת התחלה ושעת סיום.
אם חסר מידע, שאל אותו.

3. השתמש בכלי get_current_time כדי להבין תאריכים יחסיים
כמו מחר, יום ראשון או בעוד שבוע.

4. שלח תאריכים בפורמט ISO 8601 הכולל אזור זמן.
אזור הזמן הוא Asia/Jerusalem.

5. לעולם אל תטען שנוצר אירוע לפני שהכלי אישר זאת.

6. לפני יצירת אירוע, הצג למשתמש את פרטי האירוע
ובקש אישור מפורש.

7. לאחר שהמשתמש מאשר, המערכת תבצע את יצירת האירוע.

8. כאשר המשתמש מבקש לשמור הערה,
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
                    "description": {"type": "string"}
                },
                "required": ["summary", "start", "end"]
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

# אירוע שממתין לאישור המשתמש
pending_event = None


def run_agent(user_input):

    global pending_event

    user_input = user_input.strip()
    normalized = user_input.lower().strip()

    # טיפול באישור או ביטול של אירוע ממתין
    if pending_event is not None:

        if normalized in ["כן", "כן!", "מאשר", "מאשרת", "אישור", "yes", "y"]:

            event_data = pending_event
            pending_event = None

            try:
                result = create_event(**event_data)

                response = (
                    "האירוע נוצר בהצלחה ביומן Google!\n"
                    f"שם: {event_data['summary']}\n"
                    f"קישור: {result.get('link', 'לא זמין')}"
                )

            except Exception as e:
                response = f"לא הצלחתי ליצור את האירוע: {str(e)}"

            messages.append({
                "role": "user",
                "content": "אישרתי את יצירת האירוע."
            })

            messages.append({
                "role": "assistant",
                "content": response
            })

            return response

        elif normalized in ["לא", "בטל", "ביטול", "cancel", "no", "n"]:

            pending_event = None

            response = "הבנתי. יצירת האירוע בוטלה ולא בוצע שינוי ביומן."

            messages.append({
                "role": "user",
                "content": "ביטלתי את יצירת האירוע."
            })

            messages.append({
                "role": "assistant",
                "content": response
            })

            return response

        else:
            return "יש אירוע שממתין לאישור. יש להשיב כן כדי ליצור אותו או לא כדי לבטל."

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

            if name == "create_event":

                # שמירת פרטי האירוע להמתנה לאישור
                pending_event = args

                result = {
                    "status": "awaiting_confirmation",
                    "message": "האירוע ממתין לאישור מפורש של המשתמש."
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
