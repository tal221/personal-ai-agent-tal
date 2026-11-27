
from datetime import datetime
import ast
import operator
import json
import os

NOTES_FILE = "notes.json"


def get_current_time():
    now = datetime.now().astimezone()

    return {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M"),
        "day": now.strftime("%A"),
        "timezone": str(now.tzinfo)
    }


def calculator(expression):
    # מחשבון מוגבל לביטויים חשבוניים בלבד
    allowed_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv
    }

    def evaluate(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value

        if isinstance(node, ast.BinOp):
            op = allowed_operators.get(type(node.op))
            if not op:
                raise ValueError("Unsupported operator")
            return op(evaluate(node.left), evaluate(node.right))

        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value

        raise ValueError("Invalid expression")

    tree = ast.parse(expression, mode="eval")
    return {"result": evaluate(tree.body)}


def save_note(note):
    notes = []

    if os.path.exists(NOTES_FILE):
        with open(NOTES_FILE, "r", encoding="utf-8") as f:
            notes = json.load(f)

    notes.append({
        "note": note,
        "created_at": datetime.now().astimezone().isoformat()
    })

    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, ensure_ascii=False, indent=2)

    return {"status": "saved", "note": note}


def get_notes():
    if not os.path.exists(NOTES_FILE):
        return []

    with open(NOTES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
