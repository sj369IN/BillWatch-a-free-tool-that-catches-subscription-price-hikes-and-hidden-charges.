"""Find recurring charges, price increases, ended trials and duplicates."""
import csv
import io
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from statistics import median

# name: (min gap days, max gap days, charges per year)
CYCLES = {"weekly": (6, 8, 52), "every 2 weeks": (13, 15, 26),
          "monthly": (26, 35, 12), "yearly": (350, 380, 1)}


def parse_dates(values):
    slashed = [v.split("/") for v in values if "/" in v]
    day_first = any(p[0].isdigit() and int(p[0]) > 12 for p in slashed)
    formats = ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y" if day_first else "%m/%d/%Y", "%b %d, %Y"]
    out = []
    for value in values:
        for fmt in formats:
            try:
                out.append(datetime.strptime(value, fmt).date())
                break
            except ValueError:
                continue
        else:
            raise ValueError(f"Unrecognised date: {value!r}")
    return out


def read_rows(text):
    reader = csv.DictReader(io.StringIO(text))
    names = {(n or "").strip().lower(): n for n in reader.fieldnames or []}

    def column(*options):
        return next((names[o] for o in options if o in names), None)

    d = column("date", "transaction date", "posted date")
    m = column("description", "merchant", "payee", "name", "details")
    a = column("debit", "amount", "withdrawal")
    if not (d and m and a):
        raise ValueError("The CSV needs Date, Description and Amount (or Debit) columns.")
    rows = []
    for r in reader:
        raw = re.sub(r"[$,\s]", "", r[a] or "")
        if not raw:
            continue
        if raw.startswith("(") and raw.endswith(")"):
            raw = "-" + raw[1:-1]
        rows.append(((r[d] or "").strip(), (r[m] or "").strip(), float(raw)))
    if not rows:
        raise ValueError("No transactions found.")
    # If the file has negative amounts, those are the charges and positives are money in.
    signed = a.strip().lower() == "amount" and any(x[2] < 0 for x in rows)
    rows = [(x, y, abs(z)) for x, y, z in rows if not signed or z < 0]
    dates = parse_dates([x[0] for x in rows])
    return [(day, y, z) for day, (_, y, z) in zip(dates, rows)]


def clean(name):
    """NETFLIX.COM 8842 -> netflix.com, so reference numbers do not split a merchant."""
    return " ".join(re.sub(r"[#*]|\b\w*\d{3,}\w*\b", " ", name.lower()).split()) or name.lower()


def analyze(text):
    rows = read_rows(text)
    counts = Counter((day, clean(n), amt) for day, n, amt in rows)
    duplicates = [{"name": n.title(), "amount": amt, "date": day.isoformat(), "times": c}
                  for (day, n, amt), c in counts.items() if c > 1]
    groups = defaultdict(list)
    for day, name, amt in counts:
        groups[name].append((day, amt))
    latest = max(day for day, _, _ in rows)
    subs = []
    for name, items in groups.items():
        items.sort()
        if len(items) < 2:
            continue
        gap = median((b[0] - a[0]).days for a, b in zip(items, items[1:]))
        cycle = next((k for k, (lo, hi, _) in CYCLES.items() if lo <= gap <= hi), None)
        if not cycle:
            continue
        trial = items[0][1] <= 1.5 < items[-1][1]
        amounts = [amt for _, amt in items[1 if trial else 0:]]
        typical = median(amounts)
        if any(abs(x - typical) > 0.35 * typical for x in amounts):
            continue  # varies too much, probably ordinary shopping
        current = amounts[-1]
        previous = next((x for x in reversed(amounts[:-1]) if x != current), current)
        low, high, per_year = CYCLES[cycle]
        subs.append({"name": name.title(), "amount": current, "previous": previous,
                     "cycle": cycle, "yearly": round(current * per_year, 2),
                     "last": items[-1][0].isoformat(), "trial": trial,
                     "increased": current > previous * 1.01,
                     "stopped": (latest - items[-1][0]).days > high * 1.5})
    subs.sort(key=lambda s: -s["yearly"])
    yearly = sum(s["yearly"] for s in subs if not s["stopped"])
    return {"subscriptions": subs, "duplicates": duplicates,
            "monthly": round(yearly / 12, 2), "yearly": round(yearly, 2)}
