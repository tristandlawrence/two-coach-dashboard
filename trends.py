"""Per-day trend table in the style of the Whoop and Oura apps.
Usage: python3 trends.py <data_dir> <dash_dir>
Reads the device CSVs and dash/coach_daily.json, writes dash/trends.json ({rows, meta}).
Baselines: each device's own prior 30 nights (at least 7), median and
median +/- 1.4826 x MAD, the same robust baseline the coaches use.
"""
import sys, json
import numpy as np, pandas as pd

D, OUT = sys.argv[1], sys.argv[2]
rd = lambda n: pd.read_csv(f"{D}/{n}")

# ---- Whoop ----
w = rd("whoop.csv").rename(columns={"date": "day"})
w["whoop_asleep_h"] = (w.light_ms + w.sws_ms + w.rem_ms) / 3.6e6
w["whoop_deep_h"], w["whoop_rem_h"], w["whoop_light_h"] = w.sws_ms / 3.6e6, w.rem_ms / 3.6e6, w.light_ms / 3.6e6
w = w.rename(columns={"recovery": "whoop_recovery", "hrv": "whoop_hrv", "rhr": "whoop_rhr",
                      "resp": "whoop_resp", "spo2": "whoop_spo2", "skin_temp": "whoop_skin_temp"})
w = w[["day", "whoop_recovery", "whoop_hrv", "whoop_rhr", "whoop_resp", "whoop_spo2", "whoop_skin_temp", "whoop_asleep_h", "whoop_deep_h", "whoop_rem_h", "whoop_light_h"]]
ws = rd("whoop_sleep_detail.csv").rename(columns={"date": "day"})
ws["whoop_need_h"] = ws.need_ms / 3.6e6
ws = ws.rename(columns={"performance": "whoop_sleep_perf"})[["day", "whoop_sleep_perf", "whoop_need_h"]]
cy = rd("whoop_cycles.csv").rename(columns={"strain": "whoop_strain", "steps": "whoop_steps"})[["day", "whoop_strain", "whoop_steps"]]
st = rd("whoop_strain.csv").rename(columns={"strain": "whoop_strain"})
cy = pd.concat([cy, st[~st.day.isin(cy.day)]], ignore_index=True)

# ---- Oura ----
b = rd("oura_blocks.csv")
b = b[b.total_s >= 1800]
def night(g):
    m = g.dropna(subset=["hrv"])
    return pd.Series({
        "oura_total_h": g.total_s.sum() / 3600, "oura_deep_h": g.deep_s.sum() / 3600,
        "oura_rem_h": g.rem_s.sum() / 3600, "oura_light_h": g.light_s.sum() / 3600,
        "oura_hrv": np.average(m.hrv, weights=m.total_s) if len(m) else np.nan,
        "oura_rhr": g.lowest_hr.min(),
        "oura_resp": g.breath.mean() if g.breath.notna().any() else np.nan})
o = b.groupby("day").apply(night, include_groups=False).reset_index()
rc = rd("oura_readiness_contrib.csv").rename(columns={"score": "oura_readiness"})
rc.columns = ["day"] + [c if c == "oura_readiness" else "c_" + c for c in rc.columns[1:]]
ss = rd("oura_sleep_score.csv")[["day", "score"]].rename(columns={"score": "oura_sleep_score"})
tp = rd("oura_temp.csv").rename(columns={"temp_dev": "oura_temp_dev"})
sp = rd("oura_spo2.csv")[["day", "spo2"]].rename(columns={"spo2": "oura_spo2"})

# ---- coaches ----
cd = pd.DataFrame(json.load(open(f"{OUT}/coach_daily.json"))["rows"]).rename(columns={"date": "day"})
cd = cd[["day", "rf", "pf", "rf_tier", "pf_tier", "default_action", "state"]].rename(
    columns={"rf": "recover_score", "pf": "push_score", "rf_tier": "recover_call", "pf_tier": "push_call", "default_action": "shared_call"})

t = w
for df in (ws, cy, o, rc, ss, tp, sp, cd):
    t = t.merge(df, on="day", how="outer")
t = t.sort_values("day").reset_index(drop=True)
t = t[t.day >= "2026-08-20"].reset_index(drop=True)

def baseline(col, n=30, mn=7):
    med, lo, hi = [], [], []
    s = t[col]
    for i in range(len(t)):
        prior = s.iloc[max(0, i - n):i].dropna()
        if len(prior) < mn:
            med.append(np.nan); lo.append(np.nan); hi.append(np.nan); continue
        m = prior.median(); mad = 1.4826 * (prior - m).abs().median()
        med.append(m); lo.append(m - mad); hi.append(m + mad)
    t[col + "_base"], t[col + "_lo"], t[col + "_hi"] = med, lo, hi

for c in ("whoop_hrv", "oura_hrv", "whoop_rhr", "oura_rhr", "whoop_skin_temp"):
    baseline(c)
t["whoop_temp_dev"] = t.whoop_skin_temp - t.whoop_skin_temp_base

# sleep stages for the chart: Oura where the ring has nightly detail, else Whoop
has_o = t.oura_total_h.notna()
t["stage_src"] = np.where(has_o, "Oura", np.where(t.whoop_asleep_h.notna(), "Whoop", None))
for k in ("deep", "rem", "light"):
    t[f"stage_{k}_h"] = t[f"oura_{k}_h"].where(has_o, t[f"whoop_{k}_h"])

# 7-day rolling averages (at least 4 days present), like the apps' weekly trend lines
for c in ("whoop_recovery", "oura_readiness", "whoop_strain", "whoop_asleep_h"):
    t[c + "_7d"] = t[c].rolling(7, min_periods=4).mean()
t = t.drop(columns=["whoop_skin_temp_base", "whoop_skin_temp_lo", "whoop_skin_temp_hi"])

num = t.select_dtypes("number").columns
t[num] = t[num].round(2)
rows = json.loads(t.to_json(orient="records"))  # NaN -> null
code = open(__file__).read()
json.dump({"rows": rows, "meta": [
    {"label": "trends.py", "value": code, "type": "code", "lang": "python"},
    {"label": "Input", "value": "Whoop recovery, sleep and cycles; Oura sleep periods, readiness, sleep score, temperature and SpO2; the coaches' daily results"}]},
    open(f"{OUT}/trends.json", "w"))
print(len(rows), "days", rows[0]["day"], "to", rows[-1]["day"])
