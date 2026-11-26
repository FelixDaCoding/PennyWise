"""Smoke test for the team key AND tool calling. Run: python test_api.py"""
import tomllib
from openai import OpenAI

with open(".streamlit/secrets.toml", "rb") as f:
    secrets = tomllib.load(f)
client = OpenAI(api_key=secrets["API_KEY"], base_url=secrets["BASE_URL"])

r = client.chat.completions.create(model="gpt-6-luna", messages=[{"role": "user", "content": "Say hi in one short sentence."}], max_completion_tokens=50)
print("1) Plain chat:", r.choices[0].message.content)

tools = [{"type": "function", "function": {"name": "check_purchase", "description": "Check if the user can afford a purchase",
          "parameters": {"type": "object", "properties": {"amount": {"type": "number"}}, "required": ["amount"]}}}]
r = client.chat.completions.create(model="gpt-6-luna", tools=tools, max_completion_tokens=200,
                                   messages=[{"role": "user", "content": "Can I afford a 500 peso dinner?"}])
calls = r.choices[0].message.tool_calls
print("2) Tool calling:", f"WORKS -> {calls[0].function.name}({calls[0].function.arguments})" if calls else "model did NOT call the tool (see message below)\n   " + str(r.choices[0].message.content))
