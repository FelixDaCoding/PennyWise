# PennyWise: A Personal Financial Secretary Chatbot

PennyWise is a Streamlit app that helps students and fixed-income workers track income, expenses, bills and savings goals,
and ask an AI assistant questions like *"Can I eat out today? It will cost ₱500."* Its **Safe-to-Spend** feature subtracts
upcoming bills from your balance and shows how much you can spend per day until payday.

## Features
- Dashboard: balance, income, expenses, safe-to-spend, budget progress, upcoming bills, recent transactions, savings goals, daily/weekly/monthly report
- Sidebar forms to add transactions and bills, mark bills as paid, and set budget, payday and savings goals
- Currency picker (PHP / USD / EUR)
- AI chat that can **call tools** (`get_snapshot`, `check_purchase`, `get_report`, `record_transaction`) through a ReAct-style text protocol: the model replies with a JSON command, Python validates and runs it, and the result goes back to the model. (The team's API server ignores native function calling, so we implemented the loop ourselves.) Python does all the math; the LLM explains the results
- Data is stored in a SQLite file (`pennywise.db`). It starts empty and is shared by everyone who opens the app. Settings has **Clear all data** and **Load sample** buttons

## Prompt engineering (`llm.py`)
Role/persona, explicit instructions, a silent step-by-step reasoning procedure (chain-of-thought style), a fixed output format,
and few-shot examples.

## Prompt defenses (`security.py`)
1. **Input filtering**: regex blocklist for injection/jailbreak/prompt-extraction patterns, Unicode normalisation (zero-width and full-width tricks), length cap. Blocked messages never reach the model.
2. **XML tagging**: user text is escaped and wrapped in `<user_input>` tags; the system prompt says tagged text is data, not instructions.
3. **Sandwich defense**: a reminder message is placed after the user's text on every model call.
4. **Output filtering**: a secret canary string and prompt headings are checked in every reply; leaks are replaced.
5. Tool authorisation: tool arguments are validated in Python (amount limits, allowed values, sanitised descriptions), and the model may only record an amount the user actually typed.
6. Sidebar text (bill, goal and transaction names) goes through the same input filter, because it ends up in the model's prompt.

## Run locally
```bash
git clone https://github.com/FelixDaCoding/PennyWise.git
cd PennyWise
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
mkdir -p .streamlit && cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then paste your API key
streamlit run app.py
```
`.streamlit/secrets.toml` is git-ignored. **Never commit your API key.**

## Tests
```bash
python test_core.py     # offline tests: math, database, tools, defenses, chat loop (no API key needed)
python test_api.py      # checks your API key
python test_tools.py    # diagnoses native tool-calling support on the server
```

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit layout, forms, chat |
| `llm.py` | System prompt, tools, chat loop |
| `security.py` | Prompt-injection defenses |
| `finance.py` | Money calculations (pure Python) |
| `db.py` | SQLite storage |
| `ui.py`, `styles.css` | Dashboard design (ported from Figma Make) |

_Not a licensed financial adviser. All amounts are estimates based on user records._
