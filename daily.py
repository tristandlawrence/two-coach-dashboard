"""Daily two-coach pipeline: ingest -> engine -> sensor agreement.
Usage: python3 daily.py <work_dir>
<work_dir> contains: raw/ (tool JSON), data/ (CSVs), engine.py, ingest.py, analyse.py
Writes <work_dir>/dash/{coach_daily,app_scores,sensor_agreement,trends}.json and prints today's row.
"""
import sys, os, json, subprocess
import pandas as pd

W = os.path.abspath(sys.argv[1])
run = lambda *a: subprocess.run([sys.executable, *a], cwd=W, check=True, capture_output=True, text=True).stdout
print("ingest:", run("ingest.py", "raw", "data").strip())
run("engine.py", "data", "dash")
run("analyse.py", "data")
print("trends:", run("trends.py", "data", "dash").strip())
print("sleep habits:", run("sleep_phases.py", "data", "dash").strip())
print("focus week:", run("focus_check.py", "data", "dash").strip())

a = pd.read_csv(f"{W}/data/agreement.csv").round(2)
code = open(f"{W}/analyse.py").read()
json.dump({"rows": json.loads(a.to_json(orient="records")),
           "meta": [{"label": "analyse.py", "value": code, "type": "code", "lang": "python"},
                    {"label": "Input", "value": "Nights recorded by both Whoop and Oura"}]},
          open(f"{W}/dash/sensor_agreement.json", "w"))

d = json.load(open(f"{W}/dash/coach_daily.json"))["rows"]
last = d[-1]
print("latest:", json.dumps(last))
print("paired_nights:", int(a.n.max()), "date_range:",
      pd.read_csv(f"{W}/data/paired_nights.csv").iloc[:, 0].agg(["min", "max"]).tolist())
