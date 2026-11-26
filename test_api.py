"""Step 1: smoke test. Run: python test_api.py
Reads the key from .streamlit/secrets.toml so nothing is hardcoded."""
import tomllib
from openai import OpenAI

with open(".streamlit/secrets.toml", "rb") as f:
    secrets = tomllib.load(f)

client = OpenAI(api_key=secrets["API_KEY"], base_url=secrets["BASE_URL"])

response = client.chat.completions.create(
    model="gpt-6-luna",
    messages=[{"role": "user", "content": "Say hi in one short sentence."}],
    max_completion_tokens=50,  # output tokens cost the most, keep it small
)
print(response.choices[0].message.content)
