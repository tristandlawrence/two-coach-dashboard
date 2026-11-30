# Two-Coach Health Dashboard — Requirements & Research

*Draft v0.1 · 14 Nov 2026 · Tristan*

## 1. Goal

Replace the Whoop and Oura apps with one dashboard and two AI coaches that read the same wearable data:

- **Recover coach** (Oura-style): coaches you to look after yourself.
- **Push coach** (Whoop-style): coaches you to push yourself.

When they agree, act on it. When they disagree, see why, reflect, and log the answer so patterns emerge over time.

## 2. Requirements

### 2.1 Coaching

| ID | Requirement |
|---|---|
| C1 | Two coaches that use the same data and give opposite takes on it. |
| C2 | Whether they disagree is decided by fixed, visible rules. The AI only explains the result, so it can't invent disagreement. |
| C3 | The recover coach copies Oura's rules and voice: scores against your personal baseline, 14-day balance, penalises unusually high or low activity, supportive tone. |
| C4 | The push coach copies Whoop's rules and voice: today's recovery sets a strain target, HRV is the main input, performance-focused tone. It is never deficit-focused or aggressive. |
| C5 | Push covers strength/gym, endurance/cardio and daily activity. |
| C6 | Every score shows its drivers and formula. No black-box scores (the problem with Bevel). |
| C7 | Every nudge ends with one default action, so two opinions don't add another decision to make. |
| C8 | The recover coach never catastrophises. Bodily signals are presented neutrally. |

### 2.2 Disagreement handling

| ID | Requirement |
|---|---|
| D1 | Show both coaches' reasons side by side (HRV, sleep, strain, temperature, trend). |
| D2 | Ask one short question to reflect on. |
| D3 | Log the answer, the data and the outcome over time so patterns emerge. |

### 2.3 Inputs

| ID | Input | Status |
|---|---|---|
| I1 | Wearable data (HRV, resting HR, sleep, temperature, activity, strain) | Required |
| I2 | Calendar load | Optional |
| I3 | Quick check-in (energy, mood, stress) | Optional; to be built into the morning check-in |
| I4 | Habits journal (alcohol, caffeine, late meals, screens) | Optional |
| I5 | Training plan vs actual | Optional |

### 2.4 Adaptive interaction

Daily input time, how firm the coaches are, and how many notifications you get all vary with your energy, the data, and whether the coaches agree.

- **Minimum daily input:** 30 seconds.
- **Preferred home:** the morning briefing.

Draft rules (to tune):

| Situation | Daily input | How firm | Notifications |
|---|---|---|---|
| Coaches agree, recovery high | ~30s: confirm and go | They inform, you decide | Morning only |
| Coaches agree, recovery low | ~30s | A firm call: rest | Morning only, then quiet |
| Coaches disagree | Up to ~2 min: drivers plus one question to reflect on | A call you can override | Morning, plus one alert if the data changes |
| You report low energy, whatever the data | Shortest path (30s) | Firm call, recover-leaning | Minimal |
| Data missing or stale | 30s, flagged as unreliable | Inform only | Morning only |

Open design risk: energy is partly what the check-in measures, so on a low-energy morning the system has to pick the short path *before* asking much. Default to the 30s path and expand only when you opt in.

### 2.5 Outputs

| ID | Requirement | Priority |
|---|---|---|
| O1 | Phone notifications | Must |
| O2 | A dashboard in an app on your phone | Must |
| O3 | Built into the morning briefing (and the evening reflection) | Should |
| O4 | Home Assistant cues (announcements, lights) | Could |

### 2.6 Constraints

| ID | Constraint |
|---|---|
| X1 | No wearable subscription. |
| X2 | Total running cost (AI + apps + hosting) below Whoop + Oura combined. |
| X3 | Runs in the cloud or on Home Assistant. Can't depend on a Mac or PC. |
| X4 | No self-hosted MCP server. |
| X5 | Works from the phone. |

## 3. Copying Whoop's and Oura's rules

Both use similar inputs. The difference is how far back they look and what they reward, which is where real disagreement comes from.

| | Recover coach (Oura-style) | Push coach (Whoop-style) |
|---|---|---|
| Score | Readiness 0–100. 85+ optimal, 70–84 good, 60–69 fair, under 60 pay attention | Recovery 0–100%. Green 67–100, yellow 34–66, red 0–33 |
| Time horizon | Balance contributors use 14-day weighted averages | Last night's recovery sets today's strain target |
| Main inputs | Resting HR, HRV balance, temperature deviation, sleep, sleep balance, previous-day activity, activity balance | HRV (by far the biggest), resting HR, sleep, respiratory rate |
| Activity | Unusually inactive *or* active days lower readiness | Strain 0–21 (cardio + muscular); high strain on a green day builds fitness |
| Voice | Supportive by default; Oura Advisor also offers a "direct" mode | Performance-focused. Avoid: user complaints of deficit-focus and an aggressive tone |
| Calibration | About 2 weeks to learn your baseline | About 2 weeks to calibrate |

**Rules that create real disagreement:**

1. **Last night vs trend.** Push sees a green recovery; recover sees the 14-day HRV or sleep balance slipping.
2. **Yesterday's big day.** Push counts high strain as earned; recover counts unusually high activity against readiness.
3. **Temperature.** Recover flags a temperature deviation from baseline; push may still read green.

Both algorithms are proprietary. Researchers had to model Oura's because it isn't transparent. Ours will be an approximation with every formula visible.

## 4. Why two coaches might suit ADHD and autism

No study tests a two-coach setup. The research supports the reasoning behind it but doesn't prove it works.

- **Body signals in ADHD.** A 2025 systematic review found reduced interoception was associated with higher ADHD symptoms, though the studies were small. One earlier study found no difference in adults with ADHD.
- **Body signals in autism.** Awareness of internal signals can be heightened or reduced. Researchers suggest wearables can help where awareness is reduced, but warn they can make anxiety worse where it is heightened.
- **ADHD boom and bust.** Clinicians widely describe a cycle of hyperfocus, depletion and crash. This comes mostly from clinical commentary, not trials.
- **Autistic burnout.** Difficulty recognising feelings and body signals makes early signs of burnout harder to spot. The National Autistic Society recommends energy accounting to prevent it.

**Inference (not a finding):**

- The push coach supplies momentum.
- The recover coach is an outside energy account.
- A disagreement flags the moment when hyperfocus is outrunning your body.
- Logging your answers could build up body awareness over time.

**Design implications:** C7 (one default action), C8 (no catastrophising), and the adaptive rules in 2.4.

## 5. Getting the data and hosting it

| Option | Phone-independent? | Effort | Cost | Notes |
|---|---|---|---|---|
| **A. Apple Watch + Health Auto Export → Home Assistant** | No: the phone stays in the chain | Low | App has a lifetime purchase option | iOS throttles background delivery, and it doesn't run while the phone is locked. Best for a 2-week prototype. |
| **B. Garmin + Personal API** | Yes, cloud to cloud | Medium | Free API; watch is a one-off purchase | Free, self-serve personal API (Oct 2026). Pull-only, your own data only. Some fields are removed from FIT files. Also a Home Assistant integration with Body Battery and HRV status. |
| **C. Ultrahuman ring** | Yes, if you get access | Medium | No subscription | API access isn't self-serve; you have to apply. Risk: you might not get access. |
| **D. Your own iPhone app** | No | High | AUD 149/yr developer program | A free Apple ID build expires after 7 days and has to be rebuilt on a Mac, which breaks X3. Same background limits as A. Only worth it for a native check-in screen. |

**Hosting:** Home Assistant meets O1 (phone notifications through its app) and O2 (dashboard), and is already connected to Claude, so X4 is met. AI runs as a scheduled task that feeds the morning briefing.

**Recommendation:** run option A on your current Apple Watch for two weeks to test the rules before buying a Garmin (B).

## 6. Decisions and open questions

**Decided**

- AI plays both coaches on one data source.
- Logging is optional for now.
- Interaction adapts to energy, data and agreement. Minimum 30 seconds.
- The check-in ideally runs inside the morning briefing.
- The morning briefing moves off the PC as well, to a cloud scheduled task (resolves the X3 conflict).
- Rules spec and coach instructions: see "Two-Coach Health Dashboard — Rules Spec & Coach Instructions".
- Data source is configured separately from the coach. Four test coaches: push on Whoop data only, recover on Oura data only, push on all data, recover on all data. Only the two all-data coaches are shown in production.
- Sleep stages, SpO2 and REM stay in the rules, combined across sensors. Where the sensors disagree, coaches must quote both readings.

**Open**

1. Prototype on Apple Watch first, or buy the wearable now?
2. Wearable: Garmin vs Ultrahuman vs other.
3. Where the disagreement log lives: Home Assistant, Notion (alongside the morning briefing), or elsewhere.
4. Thresholds for the adaptive rules in 2.4.
5. What the 30-second check-in asks.

## 7. Next steps

1. **Check the existing pipeline.** You've already designed Apple Health ingestion through the Home Assistant companion app and Shortcuts to Docker. If it already delivers HRV, resting HR, sleep and wrist temperature, Health Auto Export isn't needed for the prototype.
2. **Write the rules engine spec.** Exact formulas for both coaches, the three disagreement rules, and the adaptive matrix in 2.4.
3. **Write the coach voice prompts.** Recover (supportive) and push (performance, no deficit-shaming), each grounded in the rules output.
4. **Design the 30-second check-in** inside the morning briefing.
5. **Run a 2-week prototype on Apple Watch data.** Review the disagreement log, then decide on the wearable.

## Sources

- Oura — Readiness Contributors: https://support.ouraring.com/hc/en-us/articles/360057791533
- Oura — Readiness Score: https://support.ouraring.com/hc/en-us/articles/360025589793
- Oura — Readiness Score explainer: https://ouraring.com/readiness-score
- Oura Advisor launch (tone settings): https://ouraring.com/blog/oura-advisor
- WHOOP — How Recovery works: https://www.whoop.com/nz/it/thelocker/how-does-whoop-recovery-work-101/
- WHOOP — How Strain works: https://www.whoop.com/au/en/thelocker/how-does-whoop-strain-work-101
- WHOOP — The data: https://www.whoop.com/de/en/the-data/
- WHOOP community — Coach tone feedback: https://www.community.whoop.com/t/the-new-whoop-coach-feels-very-different-and-not-in-a-good-way/15960
- Gear Patrol — Whoop AI user feedback: https://www.gearpatrol.com/fitness/whoop-ai-reddit-user-feedback-pros-cons/
- Readiness modelling study (Oura): https://www.scitepress.org/publishedPapers/2025/137331/pdf/index.html
- Diminished interoceptive accuracy in ADHD (systematic review, 2025): https://pubmed.ncbi.nlm.nih.gov/39905593/
- Interoceptive awareness in ADHD (Wiersema & Godefroid, 2018): https://pmc.ncbi.nlm.nih.gov/articles/PMC6185835
- Interoception and anxiety in autistic adolescents: https://www.simplypsychology.org/interoception-and-anxiety-in-autistic-adolescents.html
- Psychology Today — ADHD burnout: https://www.psychologytoday.com/us/blog/empowered-with-adhd/202411/understanding-adhd-burnout-symptoms-causes-and-management
- National Autistic Society — Autistic fatigue: https://autism.org.uk/advice-and-guidance/mental-health/autistic-fatigue/autistic-adults
- Autistic burnout model summary (Mantzalas et al.): https://annakennedyonline.com/?p=56498
- Health Auto Export: https://www.github.com/Lybron/health-auto-export
- Spike — iOS background delivery limits: https://docs.spikeapi.com/sdk-docs/ios/background-delivery
- Garmin Connect Personal API FAQ: https://developer.garmin.com/gc-developer-program/personal/personal-faq/
- Garmin personal tier coverage: https://byteiota.com/garmin-connect-api-revamp-personal-access-free/
- Home Assistant community — Health Connect / Garmin: https://community.home-assistant.io/t/fitbit-garmin-samsung-and-gadgetbridge-data-into-ha-through-health-connect/1026801
- Ultrahuman API access: https://openwearables.io/blog/ultrahuman-api-ring-data-cgm-recovery-metrics
- Mozilla — Ultrahuman privacy review: https://www.mozillafoundation.org/ca/nothing-personal/ultrahuman-ring-privacy-review/
- Expo — Apple Developer Program free vs paid: https://expo.dev/blog/apple-developer-program-explained-free-vs-paid
- Apple Developer Program AUD pricing: https://help.deliverit.com.au/ios-mobile-app-faqs
