"""Diagnose tool calling on the team server. Run: python test_tools.py
Costs only a few AK. Paste the whole output back to Claude."""
import tomllib
from openai import OpenAI

with open(".streamlit/secrets.toml", "rb") as f:
    s = tomllib.load(f)
client = OpenAI(api_key=s["API_KEY"], base_url=s["BASE_URL"])

tools = [{"type": "function", "function": {
    "name": "check_purchase",
    "description": "Check whether the user can afford a purchase. Amount is in Philippine pesos.",
    "parameters": {"type": "object", "properties": {"amount": {"type": "number"}}, "required": ["amount"]}}}]
messages = [
    {"role": "system", "content": "You are PennyWise, a budgeting assistant for a user in the Philippines (currency: PHP). "
                                  "To answer any affordability question you MUST call the check_purchase tool."},
    {"role": "user", "content": "Can I afford a 500 peso dinner today?"},
]


def attempt(label, **kw):
    try:
        r = client.chat.completions.create(model="gpt-6-luna", messages=messages, tools=tools, max_completion_tokens=300, **kw)
        ch = r.choices[0]
        calls = [(tc.function.name, tc.function.arguments) for tc in (ch.message.tool_calls or [])]
        print(f"{label}\n   finish_reason={ch.finish_reason}  tool_calls={calls or None}")
        if not calls:
            print("   text:", (ch.message.content or "")[:200].replace("\n", " "))
    except Exception as e:
        print(f"{label}\n   ERROR: {type(e).__name__}: {str(e)[:300]}")


attempt("A) tool_choice=auto (default)")
attempt("B) tool_choice=required", tool_choice="required")
attempt("C) tool_choice=force this function", tool_choice={"type": "function", "function": {"name": "check_purchase"}})
