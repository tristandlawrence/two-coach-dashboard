"""Score each night of the sleep focus week against data/sleep_focus.csv.

Reads dash/sleep_nights.json (built by sleep_phases.py). Writes dash/focus_check.json
({rows, meta}) and prints a one-line summary. Nights not yet recorded show as pending.
Usage: python focus_check.py data dash
"""
import json, sys
import pandas as pd

D, OUT = sys.argv[1:3] if len(sys.argv) >= 3 else ["data", "dash"]
rules = pd.read_csv(f"{D}/sleep_focus.csv", dtype=str).fillna("")
nights = {r["day"]: r for r in json.load(open(f"{OUT}/sleep_nights.json"))["rows"]}


def hours(hhmm):
    h, m = map(int, hhmm.split(":"))
    h = h + m / 60
    return h + 24 if h < 12 else h  # same 12-36 scale as bed_h


rows = []
for r in rules.itertuples():
    n = nights.get(r.wake_day)
    if n is None:
        rows.append({"wake_day": r.wake_day, "night": r.night, "rule": r.rule, "target": r.target,
                     "actual": "", "met": None})
        continue
    if r.rule == "asleep_by":
        rows.append({"wake_day": r.wake_day, "night": r.night, "rule": r.rule, "target": r.target,
                     "actual": n["bed"], "met": bool(n["bed_h"] <= hours(r.target))})
    elif r.rule == "no_evening_doze":
        rows.append({"wake_day": r.wake_day, "night": r.night, "rule": r.rule, "target": "none",
                     "actual": "doze" if n["evening_doze"] else "none", "met": not n["evening_doze"]})

done = [x for x in rows if x["met"] is not None]
met = sum(x["met"] for x in done)
json.dump({"rows": rows, "meta": {"notes": [
    {"label": "Rules", "value": "Targets you set for the week (sleep_focus.csv): asleep-by times and no dozing after 5pm"},
    {"label": "Asleep time", "value": "Whoop sleep onset, local time"}]}},
    open(f"{OUT}/focus_check.json", "w"), indent=1)
print(f"{met}/{len(done)} targets met, {len(rows) - len(done)} pending")
