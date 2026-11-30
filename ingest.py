"""Upsert raw Oura/Whoop MCP tool outputs into the engine's CSVs.
Usage: python3 ingest.py <raw_dir> <data_dir>
<raw_dir> holds the JSON returned by each tool, saved verbatim (one page per file,
or a JSON list of pages). File name prefixes decide the parser:
  oura_sleep_periods*.json  oura_readiness*.json  oura_daily_sleep*.json  oura_spo2*.json
  whoop_recovery*.json      whoop_sleep*.json     whoop_cycles*.json
Existing rows for a day are replaced, so re-running is safe.
"""
import sys, json, glob, os
from datetime import datetime, timedelta
import pandas as pd

RAW, D = sys.argv[1], sys.argv[2]

def items(prefix):
    out = []
    for f in sorted(glob.glob(f"{RAW}/{prefix}*.json")):
        j = json.load(open(f))
        for page in (j if isinstance(j, list) else [j]):
            out += page.get("items", page.get("data", []))
    return out

def local_dt(iso, offset):  # Whoop: UTC timestamp + "+11:00"
    t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    sign = 1 if offset[0] == "+" else -1
    h, m = offset[1:].split(":")
    return (t + sign * timedelta(hours=int(h), minutes=int(m))).replace(tzinfo=None)

def upsert(name, new, key, cols):
    path = f"{D}/{name}"
    if not len(new):
        return 0
    new = pd.DataFrame(new)[cols].drop_duplicates(key, keep="last")
    old = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=cols)
    old = old[~old[key].isin(set(new[key]))]
    pd.concat([old, new]).sort_values(key).to_csv(path, index=False)
    return len(new)

report = {}

# ---- Oura ----
blocks = []
for p in items("oura_sleep_periods"):
    if p.get("type") not in ("long_sleep", "sleep", "late_nap") or not p.get("total_sleep_duration"):
        continue
    blocks.append({"day": p["day"], "start_local": p["bedtime_start"][11:16],
                   "total_s": p["total_sleep_duration"], "deep_s": p.get("deep_sleep_duration"),
                   "rem_s": p.get("rem_sleep_duration"), "light_s": p.get("light_sleep_duration"),
                   "hrv": p.get("average_hrv"), "lowest_hr": p.get("lowest_heart_rate"),
                   "breath": p.get("average_breath")})
if blocks:  # blocks are many-per-day: replace whole days
    days = {b["day"] for b in blocks}
    path = f"{D}/oura_blocks.csv"
    old = pd.read_csv(path)
    old = old[~old.day.isin(days)]
    pd.concat([old, pd.DataFrame(blocks).drop_duplicates(["day", "start_local"])]).sort_values(["day", "start_local"]).to_csv(path, index=False)
report["oura_blocks"] = len(blocks)

rd = items("oura_readiness")
report["oura_readiness_real"] = upsert("oura_readiness_real.csv",
    [{"day": r["day"], "score": r["score"]} for r in rd if r.get("score") is not None], "day", ["day", "score"])
report["oura_temp"] = upsert("oura_temp.csv",
    [{"day": r["day"], "temp_dev": r["temperature_deviation"]} for r in rd
     if r.get("temperature_deviation") is not None], "day", ["day", "temp_dev"])
report["oura_timing"] = upsert("oura_timing.csv",
    [{"day": r["day"], "timing": r["contributors"]["timing"]} for r in items("oura_daily_sleep")
     if (r.get("contributors") or {}).get("timing") is not None], "day", ["day", "timing"])
report["oura_spo2"] = upsert("oura_spo2.csv",
    [{"day": r["day"], "spo2": (r.get("spo2_percentage") or {}).get("average"),
      "bdi": r.get("breathing_disturbance_index")} for r in items("oura_spo2")
     if (r.get("spo2_percentage") or {}).get("average") is not None], "day", ["day", "spo2", "bdi"])

# ---- Whoop ----
sleeps = {s["id"]: s for s in items("whoop_sleep") if s.get("score_state") == "SCORED" and not s.get("nap")}
wrows = []
for r in items("whoop_recovery"):
    s = sleeps.get(r.get("sleep_id"))
    if r.get("score_state") != "SCORED" or not s:
        continue
    sc, ss = r["score"], s["score"]["stage_summary"]
    wrows.append({"date": local_dt(s["end"], s["timezone_offset"]).date().isoformat(),
                  "recovery": sc["recovery_score"], "rhr": sc["resting_heart_rate"],
                  "hrv": sc["hrv_rmssd_milli"], "spo2": sc.get("spo2_percentage"),
                  "skin_temp": sc.get("skin_temp_celsius"),
                  "light_ms": ss["total_light_sleep_time_milli"], "sws_ms": ss["total_slow_wave_sleep_time_milli"],
                  "rem_ms": ss["total_rem_sleep_time_milli"], "awake_ms": ss["total_awake_time_milli"],
                  "inbed_ms": ss["total_in_bed_time_milli"], "resp": s["score"].get("respiratory_rate")})
report["whoop"] = upsert("whoop.csv", wrows, "date",
    ["date", "recovery", "rhr", "hrv", "spo2", "skin_temp", "light_ms", "sws_ms", "rem_ms", "awake_ms", "inbed_ms", "resp"])

# strain: finished cycles only. A cycle starts at sleep onset, so it belongs to the day
# that starts 12 h after its local start (23:00 -> next day, 00:30 -> same day).
cyc = [c for c in items("whoop_cycles") if c.get("end") and c.get("score_state") == "SCORED"]
cday = lambda c: (local_dt(c["start"], c["timezone_offset"]) + timedelta(hours=12)).date().isoformat()
report["whoop_strain"] = upsert("whoop_strain.csv",
    [{"day": cday(c), "strain": c["score"]["strain"]} for c in cyc], "day", ["day", "strain"])
report["whoop_cycles"] = upsert("whoop_cycles.csv",
    [{"day": cday(c), "strain": c["score"]["strain"], "kj": c["score"].get("kilojoule"),
      "avg_hr": c["score"].get("average_heart_rate"), "max_hr": c["score"].get("max_heart_rate"),
      "steps": c.get("step_count")} for c in cyc], "day", ["day", "strain", "kj", "avg_hr", "max_hr", "steps"])

# Whoop sleep detail for every main sleep (performance, need), dated by local wake day
report["whoop_sleep_detail"] = upsert("whoop_sleep_detail.csv",
    [{"date": local_dt(s["end"], s["timezone_offset"]).date().isoformat(),
      "performance": s["score"].get("sleep_performance_percentage"),
      "consistency": s["score"].get("sleep_consistency_percentage"),
      "efficiency": s["score"].get("sleep_efficiency_percentage"),
      "need_ms": sum((s["score"].get("sleep_needed") or {}).values()),
      "asleep_ms": sum(s["score"]["stage_summary"][k] for k in ("total_light_sleep_time_milli",
                       "total_slow_wave_sleep_time_milli", "total_rem_sleep_time_milli"))}
     for s in sleeps.values()], "date", ["date", "performance", "consistency", "efficiency", "need_ms", "asleep_ms"])

# every Whoop sleep, naps included, for the sleep-habits view (needs "start")
allsl = [s for s in items("whoop_sleep") if s.get("score_state") == "SCORED" and s.get("start")]
def _ss(s, k): return (s["score"].get("stage_summary") or {}).get(k)
report["whoop_sleeps"] = upsert("whoop_sleeps.csv",
    [{"id": s["id"][:8], "start": s["start"][:19] + "Z", "end": s["end"][:19] + "Z", "nap": int(bool(s.get("nap"))),
      "inbed_ms": _ss(s, "total_in_bed_time_milli"), "awake_ms": _ss(s, "total_awake_time_milli"),
      "light_ms": _ss(s, "total_light_sleep_time_milli"), "sws_ms": _ss(s, "total_slow_wave_sleep_time_milli"),
      "rem_ms": _ss(s, "total_rem_sleep_time_milli"), "disturbances": _ss(s, "disturbance_count"),
      "cycles": _ss(s, "sleep_cycle_count"), "efficiency": round(s["score"].get("sleep_efficiency_percentage") or 0, 2),
      "nap_credit_ms": (s["score"].get("sleep_needed") or {}).get("need_from_recent_nap_milli")} for s in allsl],
    "id", ["id", "start", "end", "nap", "inbed_ms", "awake_ms", "light_ms", "sws_ms", "rem_ms", "disturbances", "cycles", "efficiency", "nap_credit_ms"])

# Oura contributors, as the Oura app shows them
RC = ["activity_balance", "body_temperature", "hrv_balance", "previous_day_activity",
      "previous_night", "recovery_index", "resting_heart_rate", "sleep_balance"]
report["oura_readiness_contrib"] = upsert("oura_readiness_contrib.csv",
    [{"day": r["day"], "score": r["score"], **{k: (r.get("contributors") or {}).get(k) for k in RC}}
     for r in rd if r.get("score") is not None], "day", ["day", "score"] + RC)
SC = ["total_sleep", "efficiency", "restfulness", "rem_sleep", "deep_sleep", "latency", "timing"]
report["oura_sleep_score"] = upsert("oura_sleep_score.csv",
    [{"day": r["day"], "score": r.get("score"), **{k: (r.get("contributors") or {}).get(k) for k in SC}}
     for r in items("oura_daily_sleep") if r.get("score") is not None], "day", ["day", "score"] + SC)

print(json.dumps(report))
