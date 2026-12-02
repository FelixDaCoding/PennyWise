"""PennyWise: Streamlit UI (design from Figma Make) + LLM chat.  Run: streamlit run app.py"""
from datetime import date, timedelta
from pathlib import Path

import streamlit as st
from openai import OpenAI

import db
import finance as fin
import llm
import security
import ui

TODAY = date.today()

st.set_page_config(page_title="PennyWise", page_icon="🏛", layout="wide")
st.markdown(f"<style>{(Path(__file__).parent / 'styles.css').read_text()}</style>", unsafe_allow_html=True)

db.init(TODAY)
S = st.session_state
if "messages" not in S:
    S.messages = [{"role": "assistant", "content": "Good day! I'm PennyWise, your financial secretary. "
                   "Ask me whether you can afford something and I'll check it against your balance and upcoming bills."}]
    S.pending = None
cur = S.get("cur", "PHP")  # value from the currency picker (created below)
sym, rate = fin.CURRENCIES[cur]
D = db.load_state(TODAY)  # used for form defaults; reloaded after the sidebar saves anything

def vet(text, maxlen):
    """Sidebar text ends up in the AI's prompt (bill and goal names), so it gets the same injection filter.
    Returns the cleaned text, or None (with a toast) if it looks like an attack."""
    t = security.clean(text)[:maxlen]
    if t and not security.screen_input(t)[0]:
        st.toast("Blocked by the input filter: that text looks like a prompt-injection attempt.")
        return None
    return t


# ---------------- sidebar: quick entry ----------------
with st.sidebar:
    t_tx, t_bill, t_set = st.tabs(["+ Transaction", "+ Bill", "Settings"])

    with t_tx, st.form("tx_form", clear_on_submit=True):
        kind = st.segmented_control("Type", ["Expense", "Income"], default="Expense", label_visibility="collapsed") or "Expense"
        amount = st.number_input(f"Amount ({sym})", min_value=0.0, step=10.0, format="%.2f")
        note = st.text_input("Description", placeholder="e.g. Groceries", max_chars=60)
        if st.form_submit_button("＋ Record" if kind == "Expense" else "＋ Add income", type="primary") and amount > 0:
            label = vet(note, 60)
            if label is not None:
                n = fin.to_php(amount, cur)
                db.add_tx(TODAY, label or kind, n if kind == "Income" else -n)

    with t_bill:
        with st.form("bill_form", clear_on_submit=True):
            b_name = st.text_input("Bill name", placeholder="e.g. Water", max_chars=40)
            b_amt = st.number_input(f"Amount ({sym})", min_value=0.0, step=10.0, format="%.2f")
            b_due = st.date_input("Due date", value=TODAY + timedelta(3))
            if st.form_submit_button("＋ Add bill", type="primary") and b_amt > 0 and b_name.strip():
                name = vet(b_name, 40)
                if name:
                    db.add_bill(name, b_due, fin.to_php(b_amt, cur))
        if D["bills"]:
            with st.form("pay_form", clear_on_submit=True):
                by_id = {b["id"]: b for b in D["bills"]}
                pick = st.selectbox("Mark a bill as paid", list(by_id), format_func=lambda i: f"{by_id[i]['name']} ({fin.fmt(by_id[i]['amt'], cur)})")
                if st.form_submit_button("✓ Mark paid", type="primary"):
                    db.pay_bill(pick, TODAY)

    with t_set:
        with st.form("settings_form"):
            budget_in = st.number_input(f"Monthly budget ({sym})", min_value=0.0, step=100.0, value=round(D["budget"] * rate, 2))
            payday_in = st.date_input("Next payday", value=D["payday"])
            g_name = st.text_input("Savings goal name", placeholder="e.g. Trip fund", max_chars=40)
            g_target = st.number_input(f"Goal target ({sym})", min_value=0.0, step=100.0)
            if st.form_submit_button("Save settings", type="primary"):
                goal = vet(g_name, 40) if g_name.strip() else ""
                if goal is not None:
                    db.set_setting("budget", fin.to_php(budget_in, cur))
                    db.set_setting("payday", payday_in.isoformat())
                    if goal and g_target > 0:
                        db.add_goal(goal, fin.to_php(g_target, cur))
                    st.toast("Settings saved")
        b1, b2 = st.columns(2)
        if b1.button("Clear all data"):
            db.clear(TODAY)
            S.messages = S.messages[:1]
            st.toast("All data cleared")
        if b2.button("Load sample"):
            db.reset(TODAY)
            S.messages = S.messages[:1]
            st.toast("Sample data loaded")

    st.markdown('<div class="side-note">PennyWise is not a licensed financial adviser. All amounts are estimates based on user records.</div>',
                unsafe_allow_html=True)

# ---------------- numbers (computed by Python, never by the LLM) ----------------
D = db.load_state(TODAY)

# ---------------- header ----------------
h1, h2, h3 = st.columns([5, 2.6, 1.2], vertical_alignment="center")
h1.markdown(ui.brand_html(), unsafe_allow_html=True)
h2.markdown(ui.payday_pill(D["days"], D["payday"]), unsafe_allow_html=True)
h3.selectbox("Currency", list(fin.CURRENCIES), key="cur", label_visibility="collapsed",
             format_func=lambda k: f"{fin.CURRENCIES[k][0]} {k}")

# ---------------- dashboard ----------------
st.markdown(ui.kpis_html(cur, D["balance"], D["income"], D["expenses"], D["bills_total"], D["per_day"], D["days"]), unsafe_allow_html=True)
st.markdown(ui.budget_html(cur, D["expenses"], D["budget"]), unsafe_allow_html=True)

c1, c2, c3 = st.columns([1.15, 1, 0.85], gap="medium", vertical_alignment="top")
c1.markdown(ui.bills_html(cur, D["bills"], TODAY), unsafe_allow_html=True)
c2.markdown(ui.receipt_html(cur, D["txs"], TODAY), unsafe_allow_html=True)
c3.markdown(ui.goals_html(cur, D["goals"]), unsafe_allow_html=True)

left, right = st.columns([0.8, 1.2], gap="medium")

with left, st.container(key="report"):
    r1, r2 = st.columns([1, 1.4], vertical_alignment="center")
    r1.markdown('<span class="card-title">Financial Report</span>', unsafe_allow_html=True)
    period = r2.segmented_control("Period", ["Daily", "Weekly", "Monthly"], default="Weekly",
                                  key="period", label_visibility="collapsed") or "Weekly"
    st.markdown(ui.report_html(cur, *fin.report(D["txs"], period, TODAY)), unsafe_allow_html=True)


# ---------------- chat ----------------
def queue_chip(text):
    S.pending = text


with right, st.container(key="chat"):
    st.markdown(ui.chat_header_html(), unsafe_allow_html=True)
    feed = st.empty()
    with st.container(key="chat_input_area"):
        with st.container(key="chips"):
            k1, k2, _ = st.columns([1, 1, 0.4])
            for col, i, label in ((k1, 0, f"Can I afford {fin.fmt(500, cur)} today?"), (k2, 1, f"Can I buy a {fin.fmt(2000, cur)} gadget?")):
                col.button(label, key=f"chip{i}", on_click=queue_chip, args=(label,))
        typed = st.chat_input('Ask PennyWise, e.g. "Can I afford this today?"')

    text = typed or S.pending
    S.pending = None
    ctx = {"cur": cur, "today": TODAY, "card": None, "changed": False}
    if text:
        ok, cleaned, reason = security.screen_input(text)  # Defense layer 1: input filtering
        if not ok:
            S.messages.append({"role": "user", "content": cleaned or text[:80], "blocked": True})
            S.messages.append({"role": "assistant", "content": security.BLOCK_REPLY, "verdict": ("BLOCKED", "bad"), "blocked": True})
        else:
            S.messages.append({"role": "user", "content": cleaned})
            feed.markdown(ui.chat_feed_html(S.messages, typing=True), unsafe_allow_html=True)
            try:
                client = OpenAI(api_key=st.secrets["API_KEY"], base_url=st.secrets["BASE_URL"])
                S.messages.append(llm.respond(S.messages, ctx, client))
            except Exception:
                S.messages.append({"role": "assistant", "content": "Sorry, I couldn't reach the AI service right now. Please try again in a moment."})
            if ctx["changed"]:
                st.rerun()  # the chat added a transaction, so refresh the dashboard numbers
    feed.markdown(ui.chat_feed_html(S.messages), unsafe_allow_html=True)
