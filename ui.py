"""HTML builders for the dashboard cards (ported from the Figma Make design).
NOTE: every string is built on ONE line with no blank lines/indentation,
otherwise Streamlit's markdown parser turns it into a code block."""
from datetime import date
from html import escape

import finance as fin


def esc(text) -> str:
    # '$' would be read as LaTeX by Streamlit's markdown
    return escape(str(text)).replace("$", "&#36;")


def badge(text, tone="neutral") -> str:
    return f'<span class="badge {tone}">{esc(text)}</span>'


def progress(pct: float, size="md") -> str:
    return f'<div class="track {size}"><div class="fill" style="width:{max(0, min(100, pct)):.0f}%"></div></div>'


def brand_html() -> str:
    return ('<div class="brand"><div class="logo">🏛</div><span class="brand-name">PennyWise</span>'
            '<span class="brand-sub">Personal Financial Secretary</span></div>')


def payday_pill(days: int, payday: date) -> str:
    return f'<div class="pill num">📅 {days} days to payday ({payday.strftime("%b %d")})</div>'


def kpis_html(cur, balance, income, expenses, bills_total, per_day, days) -> str:
    F = lambda v: esc(fin.fmt(v, cur))
    pct = round(expenses / income * 100) if income else 0

    def card(label, value, sub, icon):
        return (f'<div class="card kpi"><div class="kpi-top"><span class="label">{label}</span><span class="kpi-ico">{icon}</span></div>'
                f'<div class="num kpi-val">{value}</div><div class="kpi-sub">{sub}</div></div>')

    safe = (f'<div class="kpi-safe"><div class="kpi-top"><span class="safe-label">Safe-to-Spend</span><span class="safe-ico">✦</span></div>'
            f'<div class="num kpi-val">{F(per_day)}<span class="per"> / day</span></div><div class="safe-sub">{days} days to payday</div></div>')
    return ('<div class="kpis">'
            + card("Available Balance", F(balance), f"{pct}% of income spent", "▣")
            + card("Monthly Income", F(income), "Allowance + extras", "↙")
            + card("Total Expenses", F(expenses), f"{F(bills_total)} bills still due", "↗")
            + safe + '</div>')


def budget_html(cur, expenses, budget) -> str:
    pct = round(expenses / budget * 100) if budget else 0
    tone = "bad" if pct > 85 else "warn" if pct > 65 else "ok"
    return (f'<div class="card pad"><div class="between"><span class="card-title">Monthly Budget</span>'
            f'<span class="num muted small">{esc(fin.fmt(expenses, cur))} of {esc(fin.fmt(budget, cur))} &nbsp;{badge(f"{pct}% used", tone)}</span></div>'
            f'{progress(pct, "lg")}</div>')


def bills_html(cur, bills, today) -> str:
    rows = ""
    for b in sorted(bills, key=lambda b: b["due"]):
        d = (b["due"] - today).days
        tone = "bad" if d <= 2 else "warn" if d <= 5 else "neutral"
        txt = "Overdue" if d < 0 else "Due today" if d == 0 else f"Due in {d}d"
        rows += (f'<tr class="row"><td class="b-name"><div class="b-title">{esc(b["name"])}</div>'
                 f'<div class="num muted tiny">{b["due"].strftime("%b %d")}</div></td>'
                 f'<td>{badge(txt, tone)}</td><td class="num b-amt">{esc(fin.fmt(b["amt"], cur))}</td></tr>')
    if not rows:
        rows = '<tr><td colspan="3" class="muted small" style="padding:16px">No upcoming bills.</td></tr>'
    total = sum(b["amt"] for b in bills)
    return (f'<div class="card clip"><div class="card-head"><span class="card-title">Upcoming Bills</span>{badge(f"{len(bills)} pending")}</div>'
            f'<table class="bills"><tbody>{rows}</tbody><tfoot><tr><td colspan="2" class="tot">Total</td>'
            f'<td class="num b-amt strong">{esc(fin.fmt(total, cur))}</td></tr></tfoot></table></div>')


def receipt_html(cur, txs, today) -> str:
    month = sorted(fin.month_txs(txs, today), key=lambda t: t["date"], reverse=True)
    items = ""
    for t in month:
        pos = t["amt"] > 0
        items += (f'<li class="row"><span class="trunc"><span class="muted">{t["date"].strftime("%d")}</span> {esc(t["label"])}</span>'
                  f'<span class="nowrap {"pos" if pos else ""}">{"+" if pos else "-"}{esc(fin.fmt(abs(t["amt"]), cur))}</span></li>')
    if not items:
        items = '<li class="muted">No transactions yet.</li>'
    net = sum(t["amt"] for t in month)
    return (f'<div class="receipt-wrap"><div class="receipt"><div class="r-title num">🧾 RECENT TRANSACTIONS</div>'
            f'<div class="num r-sub">PENNYWISE LEDGER · {today.strftime("%b %d").upper()}</div><div class="dashed"></div>'
            f'<ul class="num r-list">{items}</ul><div class="dashed"></div>'
            f'<div class="num between strong r-net"><span>NET</span><span>{esc(fin.fmt(net, cur))}</span></div></div></div>')


def goals_html(cur, goals) -> str:
    out = ""
    for g in goals:
        pct = round(g["saved"] / g["target"] * 100) if g["target"] else 0
        tip = f'{fin.fmt(g["saved"], cur)} of {fin.fmt(g["target"], cur)}'
        out += (f'<div class="goal" title="{esc(tip)}"><div class="between g-top"><span class="g-name">{esc(g["name"])}</span>{badge(f"{pct}%", "ok")}</div>'
                f'{progress(pct)}<div class="num muted tiny g-hover">{esc(tip)}</div></div>')
    if not out:
        out = '<div class="muted small">No savings goals yet. Add one in Settings.</div>'
    return f'<div class="card pad"><div class="card-title mb">Savings Goals</div>{out}</div>'


def report_html(cur, labels, inc, exp) -> str:
    top = max(inc + exp + [1])
    bars = "".join(
        f'<div class="bar-col" title="{esc(l)}: in {esc(fin.fmt(i, cur))} / out {esc(fin.fmt(e, cur))}">'
        f'<div class="bar bar-in" style="height:{i / top * 100:.0f}%"></div><div class="bar bar-out" style="height:{e / top * 100:.0f}%"></div></div>'
        for l, i, e in zip(labels, inc, exp))
    names = "".join(f'<span>{esc(l)}</span>' for l in labels)
    ti, te = sum(inc), sum(exp)
    stats = "".join(f'<div class="stat"><div class="label">{k}</div><div class="num strong">{esc(fin.fmt(v, cur))}</div></div>'
                    for k, v in (("In", ti), ("Out", te), ("Net", ti - te)))
    return f'<div class="bars">{bars}</div><div class="num bar-names">{names}</div><div class="stats">{stats}</div>'


# ---------- chat ----------
def _msg(m) -> str:
    if m["role"] == "user":
        return f'<div class="msg-me"><div class="bubble-me">{esc(m["content"])}</div></div>'
    rows = ""
    if m.get("rows"):
        rows = '<div class="kv-wrap num">' + "".join(
            f'<div class="kv"><span class="muted">{esc(k)}</span><span class="strong">{esc(v)}</span></div>' for k, v in m["rows"]) + '</div>'
    stamp = ""
    if m.get("verdict"):
        text, tone = m["verdict"]
        stamp = f'<div class="stamp {tone}">{esc(text)}</div>'
    body = esc(m["content"]).replace("\n", "<br>")
    return f'<div class="msg-bot"><div class="avatar">P</div><div class="bubble-bot">{rows}<div>{body}</div>{stamp}</div></div>'


def chat_header_html() -> str:
    return f'<div class="card-head chat-head"><span class="card-title">🧾 Chat with PennyWise</span>{badge("online", "ok")}</div>'


def chat_feed_html(messages, typing=False) -> str:
    # column-reverse + reversed DOM order keeps the feed scrolled to the newest message
    parts = ['<div class="typing"><i></i><i></i><i></i></div>'] if typing else []
    parts += [_msg(m) for m in reversed(messages)]
    return '<div class="feed">' + "".join(parts) + "</div>"
