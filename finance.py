"""All money math lives here, in plain Python (no Streamlit, no LLM).
The LLM only explains these results; it never calculates them."""
from datetime import date, timedelta

# symbol, rate (1 PHP = rate units). Amounts are always STORED in PHP.
CURRENCIES = {"PHP": ("₱", 1.0), "USD": ("$", 0.0172), "EUR": ("€", 0.0159)}


def fmt(php: float, cur: str = "PHP") -> str:
    sym, rate = CURRENCIES[cur]
    v = php * rate
    body = f"{abs(v):,.0f}" if cur == "PHP" else f"{abs(v):,.2f}"
    return f"{'-' if v < 0 else ''}{sym}{body}"


def to_php(value: float, cur: str) -> float:
    return value / CURRENCIES[cur][1]


def shift_month(d: date, back: int) -> date:
    y, m = d.year, d.month - back
    while m < 1:
        m += 12
        y -= 1
    return date(y, m, min(d.day, 28))


def month_txs(txs, today):
    return [t for t in txs if (t["date"].year, t["date"].month) == (today.year, today.month)]


def month_totals(txs, today):
    cur = month_txs(txs, today)
    income = sum(t["amt"] for t in cur if t["amt"] > 0)
    expenses = -sum(t["amt"] for t in cur if t["amt"] < 0)
    return income, expenses


def days_to_payday(payday: date, today: date) -> int:
    return max(1, (payday - today).days)


def safe_to_spend(balance: float, bills_total: float, days: int) -> float:
    return max(0.0, (balance - bills_total) / max(1, days))


def check_purchase(balance: float, cost: float, bills_total: float, days: int) -> dict:
    remaining = balance - cost
    after_bills = remaining - bills_total
    if after_bills > balance * 0.35:
        verdict, tone = "YES", "ok"
    elif after_bills > 0:
        verdict, tone = "YES BUT BE CAREFUL", "warn"
    else:
        verdict, tone = "NO", "bad"
    return {
        "cost": cost,
        "remaining": remaining,
        "after_bills": after_bills,
        "per_day": max(0.0, after_bills / max(1, days)),
        "verdict": verdict,
        "tone": tone,
    }


def report(txs, period: str, today: date):
    """Returns (labels, income_list, expense_list) for Daily / Weekly / Monthly."""
    if period == "Daily":
        days = [today - timedelta(d) for d in range(6, -1, -1)]
        labels = [d.strftime("%a") for d in days]
        idx = {d: i for i, d in enumerate(days)}
        key = lambda d: idx.get(d)
    elif period == "Monthly":
        months = [shift_month(today, b) for b in range(4, -1, -1)]
        labels = [m.strftime("%b") for m in months]
        idx = {(m.year, m.month): i for i, m in enumerate(months)}
        key = lambda d: idx.get((d.year, d.month))
    else:  # Weekly = weeks of the current month
        labels = ["W1", "W2", "W3", "W4"]
        key = lambda d: min((d.day - 1) // 7, 3) if (d.year, d.month) == (today.year, today.month) else None
    inc, exp = [0.0] * len(labels), [0.0] * len(labels)
    for t in txs:
        i = key(t["date"])
        if i is None:
            continue
        (inc if t["amt"] > 0 else exp)[i] += abs(t["amt"])
    return labels, inc, exp


def sample_data(today: date):
    """Demo data that mirrors the Figma mockup (balance 3,000; bills 1,500)."""
    first = today.replace(day=1)
    ago = lambda n: max(first, today - timedelta(n))
    txs = [
        {"date": ago(1), "label": "Groceries", "amt": -650},
        {"date": ago(2), "label": "Jeepney fare", "amt": -120},
        {"date": ago(6), "label": "Coffee beans", "amt": -340},
        {"date": ago(8), "label": "Textbook", "amt": -890},
        {"date": first, "label": "Allowance", "amt": 10000},
        {"date": first, "label": "Rent share", "amt": -5000},
    ]
    past = [(10500, 7900), (10000, 6200), (10000, 7400), (9500, 6800)]
    for back, (i, e) in enumerate(past, start=1):
        d = shift_month(today, back).replace(day=15)
        txs += [{"date": d, "label": "Allowance", "amt": i}, {"date": d, "label": "Expenses (summary)", "amt": -e}]
    bills = [
        {"name": "Internet", "due": today + timedelta(2), "amt": 800},
        {"name": "Phone", "due": today + timedelta(4), "amt": 400},
        {"name": "Streaming", "due": today + timedelta(5), "amt": 300},
    ]
    goals = [
        {"name": "Emergency Fund", "saved": 3100, "target": 5000},
        {"name": "New Laptop", "saved": 21600, "target": 30000},
    ]
    return txs, bills, goals
