"""SQLite storage. One file (pennywise.db, git-ignored), shared by every visitor. Starts empty."""
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

import finance as fin

DB_PATH = Path(__file__).parent / "pennywise.db"


def _run(sql, args=(), many=False, fetch=False):
    with closing(sqlite3.connect(DB_PATH)) as c:
        c.row_factory = sqlite3.Row
        cur = c.executemany(sql, args) if many else c.execute(sql, args)
        rows = [dict(r) for r in cur.fetchall()] if fetch else None
        c.commit()
        return rows


def init(today: date):
    with closing(sqlite3.connect(DB_PATH)) as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, label TEXT NOT NULL, amt REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS bills        (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, due TEXT NOT NULL, amt REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS goals        (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, saved REAL NOT NULL, target REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS settings     (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            """
        )
    if get_setting("payday") is None:  # brand-new database: start clean (no sample data)
        _defaults(today)


def _defaults(today: date):
    set_setting("budget", "0")
    set_setting("payday", (today + timedelta(14)).isoformat())


def _wipe():
    for t in ("transactions", "bills", "goals", "settings"):
        _run(f"DELETE FROM {t}")


def seed(today: date):
    txs, bills, goals = fin.sample_data(today)
    _run("INSERT INTO transactions (date,label,amt) VALUES (?,?,?)", [(t["date"].isoformat(), t["label"], t["amt"]) for t in txs], many=True)
    _run("INSERT INTO bills (name,due,amt) VALUES (?,?,?)", [(b["name"], b["due"].isoformat(), b["amt"]) for b in bills], many=True)
    _run("INSERT INTO goals (name,saved,target) VALUES (?,?,?)", [(g["name"], g["saved"], g["target"]) for g in goals], many=True)
    set_setting("budget", "10000")
    set_setting("payday", (today + timedelta(6)).isoformat())


def reset(today: date):
    """Wipe everything and load the demo sample data."""
    _wipe()
    seed(today)


def clear(today: date):
    """Wipe everything and start empty."""
    _wipe()
    _defaults(today)


# ---- settings ----
def get_setting(key, default=None):
    r = _run("SELECT value FROM settings WHERE key=?", (key,), fetch=True)
    return r[0]["value"] if r else default


def set_setting(key, value):
    _run("INSERT INTO settings (key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))


# ---- transactions ----
def txs():
    rows = _run("SELECT id,date,label,amt FROM transactions ORDER BY date DESC, id DESC", fetch=True)
    return [{**r, "date": date.fromisoformat(r["date"])} for r in rows]


def add_tx(day: date, label: str, amt: float):
    _run("INSERT INTO transactions (date,label,amt) VALUES (?,?,?)", (day.isoformat(), label, amt))


# ---- bills ----
def bills():
    rows = _run("SELECT id,name,due,amt FROM bills ORDER BY due, id", fetch=True)
    return [{**r, "due": date.fromisoformat(r["due"])} for r in rows]


def add_bill(name: str, due: date, amt: float):
    _run("INSERT INTO bills (name,due,amt) VALUES (?,?,?)", (name, due.isoformat(), amt))


def pay_bill(bill_id: int, today: date):
    """Paying a bill removes it from 'upcoming' and records it as an expense."""
    r = _run("SELECT name,amt FROM bills WHERE id=?", (bill_id,), fetch=True)
    if r:
        add_tx(today, f"Paid {r[0]['name']}", -r[0]["amt"])
        _run("DELETE FROM bills WHERE id=?", (bill_id,))


# ---- goals ----
def goals():
    return _run("SELECT id,name,saved,target FROM goals ORDER BY id", fetch=True)


def add_goal(name: str, target: float):
    _run("INSERT INTO goals (name,saved,target) VALUES (?,?,?)", (name, 0, target))


# ---- everything the dashboard and the AI tools need ----
def load_state(today: date) -> dict:
    t, b, g = txs(), bills(), goals()
    income, expenses = fin.month_totals(t, today)
    balance = income - expenses
    bills_total = sum(x["amt"] for x in b)
    payday = date.fromisoformat(get_setting("payday", (today + timedelta(6)).isoformat()))
    days = fin.days_to_payday(payday, today)
    return {
        "txs": t, "bills": b, "goals": g, "budget": float(get_setting("budget", "10000")), "payday": payday,
        "income": income, "expenses": expenses, "balance": balance, "bills_total": bills_total,
        "days": days, "per_day": fin.safe_to_spend(balance, bills_total, days),
    }
