"""Two-coach rules engine v0.2 (trial build).
Reads device CSVs from a data folder, runs four coaches (P-W, R-O, P-F, R-F)
and writes JSON files for the dashboard.
Usage: python3 engine.py <data_dir> <out_dir>
"""
import sys, json, math, os
import numpy as np, pandas as pd

D, OUT = sys.argv[1], sys.argv[2]
SLEEP_NEED = 7.5  # hours; personal setting (default)
MIN_BASE = 7      # nights before a baseline is trusted
BASE_N = int(os.environ.get("BASE_N", 30))  # nights in the rolling baseline

def clamp(x, lo, hi): return max(lo, min(hi, x))
S1_CENTRE, S1_SLOPE = float(os.environ.get("S1C", 70)), float(os.environ.get("S1K", 10))
def s1(z):  # one-tailed contributor score, z already sign-adjusted (+ = better)
    return clamp(S1_CENTRE + S1_SLOPE * z, 0, 100)
def s2(z):  # two-tailed contributor score
    return clamp(95 - 15 * abs(z), 0, 100)

# ---------- load per-device nightly measurements ----------
w = pd.read_csv(f"{D}/whoop.csv").rename(columns={"date": "day"})
w["total_h"] = (w.light_ms + w.sws_ms + w.rem_ms) / 3.6e6
w["deep_h"] = w.sws_ms / 3.6e6
w["rem_h"] = w.rem_ms / 3.6e6
w = w.rename(columns={"resp": "resp", "skin_temp": "temp_abs", "spo2": "spo2"})
w = w[["day", "recovery", "hrv", "rhr", "total_h", "deep_h", "rem_h", "resp", "temp_abs", "spo2"]]
w["hrv_push"], w["rhr_push"] = w.hrv, w.rhr

b = pd.read_csv(f"{D}/oura_blocks.csv")
b = b[b.total_s >= 1800]  # ignore blocks under 30 min of sleep

def oura_night(g):
    g = g.copy()
    m = g.dropna(subset=["hrv"])
    # push coach reads the last block of >= 2 h (by clock order across midnight)
    order = g.start_local.map(lambda t: (int(t[:2]) + 12) % 24 * 60 + int(t[3:]))
    g = g.assign(o=order).sort_values("o")
    last = g[g.total_s >= 7200].tail(1)
    return pd.Series({
        "total_h": g.total_s.sum() / 3600, "deep_h": g.deep_s.sum() / 3600, "rem_h": g.rem_s.sum() / 3600,
        "hrv": np.average(m.hrv, weights=m.total_s) if len(m) else np.nan,
        "rhr": g.lowest_hr.min(),
        "resp": np.nanmean(g.breath) if g.breath.notna().any() else np.nan,
        "hrv_push": float(last.hrv.iloc[0]) if len(last) else np.nan,
        "rhr_push": float(last.lowest_hr.iloc[0]) if len(last) else np.nan,
        "split": len(g) > 1,
    })

o = b.groupby("day").apply(oura_night, include_groups=False).reset_index()
o = o.merge(pd.read_csv(f"{D}/oura_temp.csv"), on="day", how="left")
o = o.merge(pd.read_csv(f"{D}/oura_spo2.csv")[["day", "spo2"]], on="day", how="left")
o = o.merge(pd.read_csv(f"{D}/oura_timing.csv"), on="day", how="left")

strain = pd.read_csv(f"{D}/whoop_strain.csv").set_index("day").strain
oura_real = pd.read_csv(f"{D}/oura_readiness_real.csv").set_index("day").score
whoop_real = pd.concat([pd.read_csv(f"{D}/whoop_extra.csv").set_index("date").recovery,
                        w.set_index("day").recovery]).sort_index()

FIELDS = {  # field: (higher_is_better, two_tailed)
    "hrv": (True, False), "rhr": (False, False), "hrv_push": (True, False), "rhr_push": (False, False),
    "total_h": (True, False), "deep_h": (True, False), "rem_h": (True, False),
    "resp": (False, False), "temp": (True, True), "spo2": (True, False)}

def zscores(df, temp_col):
    """Signed z vs this device's own baseline (all prior nights, robust)."""
    df = df.sort_values("day").reset_index(drop=True).copy()
    df["temp"] = df[temp_col]
    out = []
    for i, r in df.iterrows():
        prior = df.iloc[max(0, i - BASE_N):i]  # rolling baseline, like the apps
        rec = {"day": r.day, "calibrating": len(prior) < MIN_BASE}
        base = prior if len(prior) >= MIN_BASE else df  # fall back to all nights while calibrating
        for f, (hib, two) in FIELDS.items():
            if f not in df or pd.isna(r.get(f)):
                rec[f] = np.nan; continue
            src = base[f.replace("_push", "")] if f.endswith("_push") else base[f]
            med, mad = src.median(), 1.4826 * (src - src.median()).abs().median()
            sd = mad if mad and mad > 0 else (src.std() or 1)
            z = clamp((r[f] - med) / sd, -3, 3)
            rec[f] = z if hib else -z
        out.append(rec)
    return pd.DataFrame(out).set_index("day")

zw, zo = zscores(w, "temp_abs"), zscores(o, "temp_dev")
oi = o.set_index("day")

# ---------- fused source ----------
WEIGHTS = {"hrv": (.5, .5), "rhr": (.5, .5), "hrv_push": (.5, .5), "rhr_push": (.5, .5), "total_h": (.5, .5),
           "resp": (.5, .5), "temp": (.3, .7), "deep_h": (.5, .5), "rem_h": (.5, .5), "spo2": (.5, .5)}

def fuse(day):
    rec, conf, flags = {}, {}, []
    for f, (ww, wo) in WEIGHTS.items():
        a = zw[f].get(day, np.nan) if day in zw.index else np.nan
        c = zo[f].get(day, np.nan) if day in zo.index else np.nan
        if pd.isna(a) and pd.isna(c):
            rec[f] = np.nan; conf[f] = "none"
        elif pd.isna(a) or pd.isna(c):
            rec[f] = c if pd.isna(a) else a; conf[f] = "single"
        else:
            rec[f] = (ww * a + wo * c) / (ww + wo)
            if abs(a - c) >= 1.5:
                conf[f] = "split"
                if not f.endswith("_push"): flags.append(f"SENSOR:{f}")
            else:
                conf[f] = "ok"
    return rec, conf, flags

# ---------- coaches ----------
def ewm14(series_by_day, day, field):
    s = series_by_day[field].loc[:day].dropna().tail(14)
    if not len(s): return np.nan
    wts = np.array([0.5 ** ((len(s) - 1 - i) / 5) for i in range(len(s))])
    return float(np.average(s.values, weights=wts))

def prev_day(day):
    return (pd.Timestamp(day) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")

def recover_score(day, z, conf, hist, raw_total, timing, has_strain):
    """Oura-style readiness. Returns score, contributors, drivers."""
    c = {}
    if not pd.isna(raw_total): c["Last night's sleep"] = (s1((raw_total - SLEEP_NEED) / 0.75), .17, "total_h")
    q = [v for v in [z.get("deep_h"), z.get("rem_h")] if not pd.isna(v)]
    if q: c["Sleep quality"] = (s1(0.6 * (z.get("deep_h") or 0) + 0.4 * (z.get("rem_h") or 0)), .05, "deep_h")
    bal = ewm14(hist, day, "total_h")
    if not pd.isna(bal): c["Sleep balance"] = (s1((bal - SLEEP_NEED) / 0.75), .13, "total_h")
    if not pd.isna(timing): c["Sleep timing"] = (float(timing), .05, None)
    if not pd.isna(z.get("rhr")): c["Resting HR"] = (s1(z["rhr"]), .13, "rhr")
    hb = ewm14(hist, day, "hrv")
    if not pd.isna(hb): c["HRV balance"] = (s1(hb), .17, "hrv")
    if not pd.isna(z.get("temp")): c["Body temperature"] = (s2(z["temp"]), .10, "temp")
    if not pd.isna(z.get("spo2")): c["Overnight breathing"] = (s1(z["spo2"]), .05, "spo2")
    if has_strain:
        st = strain.get(prev_day(day))
        if st is not None and not pd.isna(st):
            sz = (st - strain.median()) / (strain.std() or 1)
            c["Previous-day activity"] = (s2(sz), .08, None)
    # halve weight of any split-sensor field
    tot = sum(wt * (0.5 if conf.get(f) == "split" else 1) for _, wt, f in c.values())
    score = sum(v * wt * (0.5 if conf.get(f) == "split" else 1) for v, wt, f in c.values()) / tot
    return round(score), {k: round(v[0]) for k, v in c.items()}

def push_score(z, conf):
    parts = {"HRV": ("hrv_push", .55), "Resting HR": ("rhr_push", .18), "Sleep performance": ("total_h", .12),
             "Deep sleep": ("deep_h", .05), "Respiratory rate": ("resp", .04), "SpO2": ("spo2", .03),
             "Skin temperature": ("temp", .03)}
    num = den = 0; contrib = {}
    for name, (f, wt) in parts.items():
        v = z.get(f)
        if pd.isna(v): continue
        if f == "temp": v = -abs(v)
        wt = wt * (0.5 if conf.get(f) == "split" else 1)
        num += wt * v; den += wt; contrib[name] = round(float(v), 2)
    if den == 0: return None, {}
    return int(clamp(round(50 + 22 * num / den), 1, 99)), contrib

def r_tier(s): return 3 if s >= 85 else 2 if s >= 70 else 1 if s >= 60 else 0
def p_tier(s): return 3 if s >= 67 else 2 if s >= 34 else 1 if s >= 20 else 0
TIER = ["Rest", "Easy", "Moderate", "Hard"]
def r_band(s): return "Optimal" if s >= 85 else "Good" if s >= 70 else "Fair" if s >= 60 else "Pay attention"
def p_band(s): return "Green" if s >= 67 else "Yellow" if s >= 34 else "Red"

def counters(all_z, own_tier, other_tier):
    """Strongest drivers (from all data, both coaches) pointing toward the other coach's call."""
    if other_tier is None or other_tier == own_tier:
        sign = 1 if own_tier <= 1 else -1
    else:
        sign = 1 if other_tier > own_tier else -1
    items = [(k, v) for k, v in all_z.items() if v * sign >= 1.0]
    items.sort(key=lambda x: -abs(x[1]))
    return [f"{k} ({'+' if v > 0 else ''}{v:.1f} SD)" for k, v in items[:2]]

def all_drivers(rf_c, pf_c):
    z = {k: (v - S1_CENTRE) / S1_SLOPE for k, v in rf_c.items()}
    for k, v in pf_c.items():
        name = k if k not in z else k + " (last block)"
        z[name] = v
    return z

days = sorted(set(zw.index) | set(zo.index))
hist_w = w.set_index("day")[["total_h", "hrv"]].assign(hrv=zw.hrv)
hist_o = o.set_index("day")[["total_h"]].assign(hrv=zo.hrv)
rows = []
for day in days:
    f, conf, sflags = fuse(day)
    zwd = zw.loc[day].to_dict() if day in zw.index else {}
    zod = zo.loc[day].to_dict() if day in zo.index else {}
    raw_o = oi.total_h.get(day, np.nan) if day in oi.index else np.nan
    raw_w = w.set_index("day").total_h.get(day, np.nan)
    raw_f = np.nanmean([raw_o, raw_w]) if not (pd.isna(raw_o) and pd.isna(raw_w)) else np.nan
    timing = oi.timing.get(day, np.nan) if day in oi.index else np.nan
    hist_f = pd.concat([hist_w, hist_o]).groupby(level=0).mean().sort_index()

    pw, pw_c = push_score(zwd, {}) if zwd else (None, {})
    po, _ = push_score(zod, {}) if zod else (None, {})
    ro, ro_c = recover_score(day, zod, {}, hist_o, raw_o, timing, False) if zod else (None, {})
    pf, pf_c = push_score(f, conf)
    rf, rf_c = recover_score(day, f, conf, hist_f, raw_f, timing, True)

    flags = list(sflags)
    if day in oi.index and bool(oi.split.get(day)): flags.append("SPLIT")
    if not pd.isna(timing) and timing < 50: flags.append("LATE")
    if not zwd or not zod: flags.append("SINGLE")
    if (day in zw.index and zw.calibrating.get(day)) or (day in zo.index and zo.calibrating.get(day)):
        flags.append("CALIBRATING")
    rt, pt = r_tier(rf), p_tier(pf) if pf is not None else None
    if pf is not None:
        if pt == 3 and ((ewm14(hist_f, day, "hrv") or 0) <= -1 or (ewm14(hist_f, day, "total_h") or SLEEP_NEED) - SLEEP_NEED <= -0.75): flags.append("TREND")
        if pt <= 1 and rf >= 70: flags.append("ACUTE")
        if strain.get(prev_day(day), 0) >= strain.quantile(.9) and pt >= 2: flags.append("BIGDAY")
        if (oi.temp_dev.get(day, 0) if day in oi.index else 0) >= 0.3 and pt == 3: flags.append("TEMP")
        gap = abs(pt - rt)
        state = "Agree" if gap == 0 else "Mild disagreement" if gap == 1 and not any(
            x in flags for x in ["TREND", "ACUTE", "BIGDAY", "TEMP", "SPLIT"]) else "Strong disagreement"
        if any(x in flags for x in ["TEMP"]) or rf < 60: default = rt
        elif gap == 0: default = rt
        else: default = (pt + rt) // 2
    else:
        gap, state, default = None, "Push coach has no data", rt
    # where the disagreement comes from (single-device vs all-data coaches)
    src = ""
    if pw is not None and ro is not None and pf is not None:
        single_gap, fused_gap = abs(p_tier(pw) - r_tier(ro)), abs(pt - rt)
        src = ("Interpretation" if fused_gap > 0 and single_gap > 0 else
               "Sensors" if single_gap > 0 and fused_gap == 0 else
               "Combining sensors" if fused_gap > 0 and single_gap == 0 else "None")
    rows.append({
        "date": day,
        "oura_real": None if pd.isna(oura_real.get(day, np.nan)) else int(oura_real.get(day)),
        "whoop_real": None if pd.isna(whoop_real.get(day, np.nan)) else int(whoop_real.get(day)),
        "pw": pw, "po": po, "ro": ro, "pf": pf, "rf": rf,
        "pw_tier": TIER[p_tier(pw)] if pw is not None else None,
        "ro_tier": TIER[r_tier(ro)] if ro is not None else None,
        "pf_tier": TIER[pt] if pt is not None else None, "rf_tier": TIER[rt],
        "pf_band": p_band(pf) if pf is not None else None, "rf_band": r_band(rf),
        "state": state, "source_of_disagreement": src,
        "default_action": TIER[default], "flags": " ".join(flags),
        "rf_counter": "; ".join(counters(all_drivers(rf_c, pf_c), rt, pt)),
        "pf_counter": "; ".join(counters(all_drivers(rf_c, pf_c), pt, rt)) if pf is not None else "",
        "rf_drivers": json.dumps(rf_c), "pf_drivers": json.dumps(pf_c),
        "split_fields": " ".join(k for k, v in conf.items() if v == "split" and not k.endswith("_push")),
    })

daily = pd.DataFrame(rows)
real = pd.DataFrame({"date": sorted(set(oura_real.index) | set(whoop_real.index))})
real["oura_real"] = real.date.map(lambda d: None if pd.isna(oura_real.get(d, np.nan)) else int(oura_real[d]))
real["whoop_real"] = real.date.map(lambda d: None if pd.isna(whoop_real.get(d, np.nan)) else int(whoop_real[d]))

import os; os.makedirs(OUT, exist_ok=True)
code = open(__file__).read()
meta = [{"label": "engine.py", "value": code, "type": "code", "lang": "python"},
        {"label": "Inputs", "value": "Whoop recovery/sleep/cycles and Oura sleep periods/readiness/SpO2, pulled via your connected Whoop and Oura servers"},
        {"label": "Rules", "value": "Rules spec v0.2 (two-coach-rules-and-instructions.md)"}]
def dump(name, df):
    recs = json.loads(df.to_json(orient="records"))
    json.dump({"rows": recs, "meta": meta}, open(f"{OUT}/{name}", "w"))
dump("coach_daily.json", daily)
dump("app_scores.json", real)
print(daily[["date", "oura_real", "ro", "whoop_real", "pw", "rf", "pf", "rf_tier", "pf_tier", "state", "source_of_disagreement", "default_action", "flags"]].to_string(index=False))
