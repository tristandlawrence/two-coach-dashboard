# Two-Coach Health Dashboard — Trial Tests

*v0.1 · 14 Nov 2026 · Tristan · companion to the Requirements and Rules Spec docs*

Two tests:

- **Test 1 (now):** do the devices agree on the measurements the coaches use, and what does each device collect that others don't?
- **Test 2 (4 weeks):** can the two-coach briefing and dashboard replace the Whoop and Oura apps and their coaching?

---

## Test 1a — Do the devices agree on the measurements?

**Data:** 12 nights where both devices recorded, 31 Oct – 12 Nov 2026 (excluding 3 Nov). Whoop data from its recovery and sleep records; Oura from its sleep periods, with all night-time sleep blocks combined. Daytime naps are excluded.

**Apple Watch:** not tested yet. The Apple Health export folder is empty, because the Shortcut that writes it hasn't run.

| Measurement | Oura avg | Whoop avg | Oura − Whoop | 95% of nights differ by | Correlation (r) | Same day-to-day direction |
|---|---|---|---|---|---|---|
| **Total sleep (h)** | 6.49 | 6.48 | 0.0 | −0.4 to +0.4 | **0.99** | 91% |
| **HRV (ms, RMSSD)** | 32.7 | 35.6 | −2.8 | −8.4 to +2.8 | **0.93** | 82% |
| **Resting HR (bpm)\*** | 68.7 | 77.3 | −8.7 | −11.8 to −5.5 | 0.80 | 64% |
| **Respiratory rate (/min)** | 15.4 | 15.4 | 0.0 | −1.1 to +1.1 | 0.78 | 55% |
| **Temperature deviation (°C)** | −0.08 | 0.00 | −0.1 | −1.2 to +1.0 | 0.63 | 82% |
| REM sleep (h) | 1.12 | 1.64 | −0.52 | −1.3 to +0.3 | 0.56 | 55% |
| SpO2 (%) | 97.7 | 96.0 | +1.7 | −0.7 to +4.2 | 0.21 | 40% |
| Deep sleep (h) | 1.56 | 1.79 | −0.22 | −1.0 to +0.6 | 0.14 | 64% |

\*Different definitions: Oura reports the lowest heart rate of the night, while Whoop's resting HR is a sleep average. The two numbers aren't interchangeable, but they rise and fall together.

**What this means:**

1. **The measurements the coaches depend on agree.** Sleep duration and HRV agree closely, and resting HR and respiratory rate agree well enough, once each device is compared with its own baseline. Example: on 12 Nov both devices measured HRV at 21.9 ms, yet Whoop scored recovery at 19% and Oura scored readiness at 67. **That disagreement came from how each app interprets the same body signal, not from the sensors.** This supports the core idea of the project.
2. **Sleep stages and SpO2 don't agree.** Deep sleep (r 0.14) and SpO2 (r 0.21) are close to unrelated between devices, and Whoop records about 30 minutes more REM. **Rule change (spec v0.2):** they stay in the coaching rules, with low weights. They're combined across sensors, and a `SENSOR` flag fires when the devices disagree. Coaches must then quote every device's reading and can't use the disagreement as evidence. That keeps sensor disagreement separate from coach disagreement.
3. **Temperature agrees moderately.** It's usable as a direction flag (it moved the same way 82% of the time), but not for exact thresholds. Keep the temperature rule at ≥ 0.3 °C, and require it to show on two nights in a row before it fires.
4. **Baselines must be per device.** HRV differs by about 3 ms and resting HR by about 9 bpm between devices, so switching devices means re-learning the baseline (a 14-day calibration).

### Apple Watch vs Oura and Whoop (Health Auto Export, 7–14 Nov)

The watch recorded sleep on 6 of 8 nights, and only part of the night on 14 Nov (it came off around 3 am). Whoop has no data after 12 Nov, so the Whoop comparisons cover 4–6 nights. **These are indicative only.**

| Measurement | vs Oura: r (Apple − Oura) | vs Whoop: r (Apple − Whoop) | Read |
|---|---|---|---|
| Total sleep | 0.26 (−0.4 h)* | 0.86 (0.0 h) | Good when the watch is worn all night. *Dragged down by the partial night on 14 Nov. |
| Deep sleep | 0.13 (−45 min) | 0.85 (−41 min) | Apple reads much less deep sleep than both |
| REM | 0.72 (+11 min) | 0.96 (−12 min) | Reasonable |
| HRV (Apple's own SDNN) | 0.67 | 0.45 | Only 2–6 readings a night |
| HRV (RMSSD calculated from Apple's heartbeat data) | 0.68 (−3 ms) | 0.49 (−5 ms) | Same measure as Oura and Whoop, but sparse |
| Lowest sleeping HR | 0.45 (−1 bpm) | 0.69 (−11 bpm†) | †Whoop reports a sleep average, not the lowest |
| Respiratory rate | 0.81 (+0.5) | 0.66 (+0.6) | Good |
| SpO2 | 0.62 (−0.8) | 0.52 (+1.0) | Apple sits between the two |
| Temperature deviation | 0.39 | −0.77 | Unreliable on these nights |

**What this means:**

1. **Apple's HRV is the weakest input** (2–6 readings a night). In the all-data source it keeps its 0.25 weight, and it can't support the push coach on its own.
2. **Apple's daily resting HR (69–93) is a daytime figure.** Don't use it: take the lowest sleeping HR from the watch's own heart-rate readings instead.
3. **Health Auto Export copies Oura and Whoop sleep exactly**, apart from one duplicated Oura night (13 Nov), so duplicates must be removed. But **it carries none of Oura's or Whoop's HRV, readiness, recovery or strain**, so it can't replace their own connections.
4. **Coverage is the main risk with the watch.** It recorded 6 of 8 nights and came off mid-night on 14 Nov, and charging overnight breaks the record. The ring and band don't have that gap.

**Limits:** only 12 paired nights, one person, and a week that included several broken nights. Rerun at 30+ nights, with the Apple Watch added.

---

## Test 1b — What does each device collect that others don't?

| Device | Subscription | Unique or standout measurements | Fit for the coaches |
|---|---|---|---|
| **Whoop 5.0 / MG** | Yes | Strain (cardio plus muscular load), Strength Trainer, sleep need and sleep debt, Healthspan / WHOOP Age. MG adds ECG and Blood Pressure Insights (beta, cuff-calibrated). | Best "push" data, especially muscular load. |
| **Oura Ring 4/5** | Yes | Readiness with 14-day balance contributors, finger temperature deviation, SpO2 plus breathing disturbance index, Resilience, daytime stress. | Best "recover" data. |
| **Apple Watch (S11 / Ultra 3)** | No | ECG, AFib History, hypertension notifications, sleep apnoea notifications, Vitals out-of-range alerts, wrist temperature, Sleep Score, VO₂ max, GPS. | Strong on health screening. HRV is SDNN, sampled sporadically. Strain has to be derived. |
| **Garmin (Venu 4, Forerunner 70/170/265+)** | No (core) | Training Readiness, HRV Status (7-day), Body Battery, Training Load / Status, Recovery Time, VO₂ max, GPS. Free personal API. | Closest no-subscription match for "push". Data reaches the cloud without your phone. |
| **Ultrahuman Ring Pro** | No (core) | Sleep, HRV, temperature, circadian timing, caffeine window. AFib detection behind a paid add-on. CGM and blood test integrations. AI coach (Jade). | Closest no-subscription match for "recover". API access needs an application. |

**What no alternative fully replaces:** Whoop's **muscular** strain from Strength Trainer. Garmin's training load covers heart-rate load but not set-by-set muscular load. If strength training stays a "push" goal, the coaches will need a strength log (RPE × minutes), as the rules spec already allows.

**What every option provides:** all the measurements the coaches depend on (HRV, resting HR, sleep duration, respiratory rate, temperature trend, heart-rate-based activity). That means the two-coach design doesn't tie you to any one device.

---

## Test 2 — Can the briefing replace the Whoop and Oura apps?

**Question:** over 4 weeks, does the two-coach briefing (morning briefing plus dashboard) give you what you currently get from the Whoop and Oura apps' coaching?

### Four test coaches (spec v0.2, Part 0)

All four run every day from Day 1. You only see **P-F** and **R-F**. P-W and R-O are logged quietly in the background.

| Coach | Data | Compared against | Pass |
|---|---|---|---|
| P-W Push · Whoop-only | Whoop | Whoop's real recovery band | Same band on ≥ 70% of days |
| R-O Recover · Oura-only | Oura | Oura's real readiness band | Same band on ≥ 70% of days |
| P-F Push · all data | All devices | P-W | The share of days where combining sensors changes the tier, reported (no pass mark: this is what we're learning) |
| R-F Recover · all data | All devices | R-O | As above |

**What we learn on disagreement days:**
- **P-W ≠ R-O but P-F = R-F:** the disagreement came from the sensors.
- **P-F ≠ R-F:** a real difference in interpretation (the core idea of the project).

The weekly review shows the count of each.

**Swapping devices:** replacing a device later (Garmin, Ultrahuman) only means adding a data source and rerunning the comparisons. The coaches' rules stay the same.

### Design

| Phase | Weeks | What you do | What we measure |
|---|---|---|---|
| **A: Shadow** | 1–2 | Use the Whoop and Oura apps as normal. Read the two-coach briefing every morning (30-second check-in). | Usefulness rating, how often the coaches' call differs from the apps' advice, and what the apps gave that the briefing didn't. |
| **B: Replace** | 3–4 | Move the Whoop and Oura apps off the home screen. Open them only when the briefing didn't cover something, and log the reason with one tap. | App opens (Screen Time), reasons for opening, usefulness rating, whether you followed the default action. |
| **Check** | 6 | One-week follow-up after a week off structured review. | Is it still used once the novelty has worn off? |

**Why phases and a follow-up:** new tools get used heavily at first because they're new, which is a common pattern with ADHD and a recognised trial bias. Phase B tests real replacement, and week 6 tests whether it sticks.

### Daily capture (inside the 30-second check-in)

1. Energy 1–5 (already part of the design).
2. "Was today's briefing useful?" 1–5.
3. Phase B only, when you open Whoop or Oura: why? One tap from: Live strain during a workout · Sleep detail · Check a number · Didn't trust the briefing · Habit · Other.

### Weekly capture (in the Sunday evening reflection)

- Disagreement days: did the reflection question tell you something? (yes/no per day)
- Any "must-have" feature missing? These go into a gap list.

### Pass criteria (agree these before starting)

| Measure | Pass |
|---|---|
| Whoop and Oura app opens in Phase B | ≤ 2 per week combined |
| Usefulness rating | ≥ 4 on ≥ 70% of days |
| Check-in completed | ≥ 80% of mornings |
| Must-have gaps at the end | ≤ 3, each with a known fix |
| Disagreement days that produced an insight | ≥ 50% |
| Week 6 usefulness and completion | No more than 20% below Phase B |

### Prerequisites

- [ ] Whoop worn and syncing daily (currently missing since 12 Nov).
- [ ] Apple Health export Shortcut running (folder currently empty).
- [ ] A daily coach run that pulls Oura and Whoop and writes the briefing. **Constraint:** the Oura and Whoop connections currently run through your PC, so the trial depends on the PC being on. That's acceptable for a trial but conflicts with the no-PC requirement for the final version.
- [ ] Dashboard: one page showing today's two scores, both coaches' cases, the reason for any disagreement, and a 14-day trend.
- [x] Rules spec v0.2: separate data sources, four test coaches, sensor combining with `SENSOR` flags, split-night rule, borrowing data when a device is missing, sleep timing contributor.
- [ ] Still open: temperature rule should require two nights in a row. Add it to v0.3 after the first week's data.

---

## Sources

- Ultrahuman Ring Pro specs and features: https://the5krunner.com/specs/ultrahuman/ring-pro/ · https://futurefive.com.au/story/ultrahuman-unveils-ring-pro-jade-ai-health-coach · https://www.croma.com/unboxed/ultrahuman-ring-pro-launched-globally
- Garmin training features: https://www.shoulditrain.com/garmin · https://the5krunner.com/garmin-features/training/
- WHOOP 5.0 / MG: https://www.whoop.com/press-center/whoop-unveils-5.0-MG · https://www.whoop.com/thelocker/everything-whoop-launched-in-2025 · https://techradar.com/health-fitness/smartwatches/whoop-unveils-two-brand-new-wearables-three-new-subscription-tiers
- Apple Watch health features: https://www.apple.com/ios/health/ · https://support.apple.com/bn-in/guide/watch/apdb93ea3872 · https://www.sanolabs.eu/blog/apple-watch-health-sensors-2026/
- Device data: Whoop and Oura APIs via your connected servers, pulled 14 Nov 2026 (raw CSVs and analysis script attached).
