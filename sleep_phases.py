"""Night-by-night sleep habits for the dashboard's "Sleep habits by phase" section.
Usage: python3 sleep_phases.py <data_dir> <dash_dir>
Reads whoop_sleeps.csv (every Whoop sleep, naps included), oura_blocks.csv, oura_sleep_score.csv
phases.csv (start,phase,marker: each phase runs from its start night to the next one's)
and markers.csv (day,label,kind: extra chart markers, dated by the night's wake-up day).
Writes dash/sleep_nights.json and dash/events.json ({rows, meta}).

A night is dated by the local day it ends (the wake-up day), like the rest of the dashboard.
"""
import sys, json
from datetime import timedelta
import pandas as pd

D, OUT = sys.argv[1], sys.argv[2]
PH = pd.read_csv(f"{D}/phases.csv", dtype=str).fillna("")
PH["start"] = pd.to_datetime(PH.start)
PH = PH.sort_values("start")
DST = pd.Timestamp("2026-10-03T16:00Z")  # Melbourne moves to +11 at 02:00 on 4 Oct

s = pd.read_csv(f"{D}/whoop_sleeps.csv").drop_duplicates("id")
for c in ("start", "end"):
    s[c] = pd.to_datetime(s[c], utc=True)
loc = lambda t: (t + timedelta(hours=10 if t < DST else 11)).tz_localize(None)
s["s_loc"], s["e_loc"] = s.start.map(loc), s.end.map(loc)
s["asleep_h"] = (s.light_ms + s.sws_ms + s.rem_ms) / 3.6e6
main = s[s.nap == 0].copy()
main["night"] = main.e_loc.dt.normalize()
main = main.sort_values("asleep_h").drop_duplicates("night", keep="last").sort_values("start").reset_index(drop=True)
naps = s[s.nap == 1].sort_values("start")

clock = lambda t: t.hour + t.minute / 60
main["bed_h"] = main.s_loc.map(lambda t: (clock(t) - 12) % 24 + 12)  # 12..36, so 1 am = 25
main["wake_h"] = main.e_loc.map(clock)
main["day_naps"], main["evening_doze"], main["nap_min"] = 0, False, 0.0
for _, n in naps.iterrows():
    nxt = main[main.start > n.start]
    if not len(nxt):
        continue
    i = nxt.index[0]
    main.loc[i, "nap_min"] += round(n.asleep_h * 60)
    if n.s_loc.hour >= 17:
        main.loc[i, "evening_doze"] = True
    elif n.s_loc.hour >= 8:
        main.loc[i, "day_naps"] += 1
# Whoop sometimes folds an evening doze into the night: a "night" that starts before 9 pm
main.loc[main.s_loc.map(lambda t: 12 <= t.hour < 21), "evening_doze"] = True

# Oura: a second block that starts between 5 pm and 11 pm before the main one is an evening doze
b = pd.read_csv(f"{D}/oura_blocks.csv")
b["start_h"] = b.start_local.str.slice(0, 2).astype(int)
longest = b.groupby("day").total_s.transform("max")
eve = b[(b.total_s < longest) & b.start_h.between(17, 22)].day.unique()
ob = b.groupby("day").agg(oura_blocks=("total_s", "size")).reset_index()
main["day"] = main.night.dt.strftime("%Y-%m-%d")
main.loc[main.day.isin(eve), "evening_doze"] = True
ss = pd.read_csv(f"{D}/oura_sleep_score.csv")[["day", "restfulness"]].rename(columns={"restfulness": "oura_restfulness"})
m = main.merge(ob, on="day", how="left").merge(ss, on="day", how="left")
m = m[m.night >= "2026-08-20"]

m["phase"] = m.night.map(lambda d: PH[PH.start <= d].phase.iloc[-1] if (PH.start <= d).any() else PH.phase.iloc[0])
hhmm = lambda t: t.strftime("%H:%M")
rows = pd.DataFrame({
    "day": m.day, "phase": m.phase,
    "bed": m.s_loc.map(hhmm), "wake": m.e_loc.map(hhmm),
    "bed_h": m.bed_h.round(2), "wake_h": m.wake_h.round(2),
    "asleep_h": m.asleep_h.round(2), "awake_min": (m.awake_ms / 6e4).round(0),
    "disturbances": m.disturbances, "efficiency": m.efficiency.round(1),
    "late_bed": m.bed_h >= 24.5, "early_wake": m.wake_h < 6, "very_early_wake": m.wake_h < 5,
    "day_naps": m.day_naps, "evening_doze": m.evening_doze, "nap_min": m.nap_min,
    "oura_blocks": m.oura_blocks, "oura_restfulness": m.oura_restfulness,
})
code = open(__file__).read()
recs = json.loads(rows.to_json(orient="records"))
json.dump({"rows": recs, "meta": [
    {"label": "sleep_phases.py", "value": code, "type": "code", "lang": "python"},
    {"label": "Input", "value": "Every Whoop sleep and nap since 20 Aug (whoop_sleeps.csv); Oura sleep blocks and sleep-score contributors"}]},
    open(f"{OUT}/sleep_nights.json", "w"))

ev_rows = [{"day": r.start.strftime("%Y-%m-%d"), "label": r.marker, "kind": "milestone"} for r in PH.itertuples() if r.marker]
ev_rows += pd.read_csv(f"{D}/markers.csv", dtype=str).to_dict("records")
json.dump({"rows": ev_rows, "meta": [
    {"label": "sleep_phases.py", "value": code, "type": "code", "lang": "python"},
    {"label": "Input", "value": "Phase start dates (phases.csv) and nights you tagged (markers.csv)"}]},
    open(f"{OUT}/events.json", "w"))
print(len(recs), "nights;", len(ev_rows), "events")
