"""Step 2: barebones PennyWise chat. Run: streamlit run app.py"""
import streamlit as st
from openai import OpenAI

MODEL = "gpt-6-luna"

# Placeholder; the real engineered prompt comes later.
SYSTEM_PROMPT = (
    "You are PennyWise, a friendly personal financial secretary. "
    "Help with budgeting and spending decisions. Keep answers short. "
    "Politely decline topics unrelated to personal finance."
)

client = OpenAI(api_key=st.secrets["API_KEY"], base_url=st.secrets["BASE_URL"])

st.title("PennyWise")
st.caption("Not a licensed financial adviser. Amounts are estimates.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

if user_input := st.chat_input("Ask PennyWise, e.g. 'Can I afford this today?'"):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}]
            + st.session_state.messages,
            max_completion_tokens=300,
        )
        reply = resp.choices[0].message.content
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})
