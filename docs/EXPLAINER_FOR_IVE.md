# Plain-English explainer — read this before adding the project to your CV

You must be able to explain every line below in your own words. If an interviewer
asks something you don't know, say "I don't know yet, here's how I'd check" —
that is a good answer. Never claim you wrote code you cannot walk through.

## What the project is (30 seconds)
"I took real NHS England open data — A&E monthly files from January 2019 to
November 2026, and elective waiting-list (RTT) files from October 2023 to
October 2026. I cleaned it with Python/pandas, loaded it into SQLite, wrote SQL
queries, made five charts with Plotly, and built a Streamlit dashboard. I
compared six trusts near Birkenhead and Chester with the North West and England."

## Words you must know
- **Type 1 A&E** = major, consultant-led emergency department. Not urgent
  treatment centres. We only use Type 1 so months are comparable.
- **Four-hour performance** = % of patients admitted, transferred or discharged
  within 4 hours of arrival. Standard is 95%. Nobody is near it now.
- **Decision to admit (DTA)** = doctor decides patient needs a bed. The 12-hour
  wait is counted from that decision, not from arrival — so real waits are longer.
- **RTT / incomplete pathways** = people referred for consultant-led treatment
  who are still waiting at month end. Pathways, not people: one person can wait
  for two treatments = two pathways.
- **18-week standard** = 92% should wait 18 weeks or less. Reality: about 66%.
- **Booked appointments** were added to A&E counts in August 2020. We include
  them in both total and over-4-hours, like NHS England's headline figure.
- **Median** = middle wait. Half wait less, half wait more. We estimated it by
  interpolation inside the weekly band where the cumulative count crosses half.

## The three findings (say the numbers slowly)
1. Nov 2026: local trusts 51.1% within 4 hours, England 59.1%, North West 57.8%.
   Nov 2019 local was 67.1%. So local is worse than England and much worse than
   before the pandemic. Liverpool lowest, 48.2%.
2. Winter worse: 51.8% in winter vs 53.4% rest of year since 2023. Busier month
   for a trust = usually worse performance, correlation −0.20. Say clearly:
   "correlation, not causation — I don't have staffing or bed data."
3. Elective improving: local within-18-weeks rose 55.4% (Oct 2023) to 65.7%
   (Oct 2026); over-a-year waits fell 16,824 to 3,868. Still far from 92%.

## Hard parts (interviewers love these)
- Column names changed three times over 2019–2026; code maps all three eras.
- Liverpool merged in Oct 2019: combined the two old trusts before that date so
  the line doesn't jump artificially.
- RTT file has 105 weekly bands and rows split by commissioner; summed to
  provider level, and avoided double-counting the C_999 total row.
- Region labels changed; North West defined explicitly, tested.
- England RTT total here (7,110,719 reported) differs from headline
  (7,396,728 with estimates for missing trusts) — explain why.

## File-by-file (what to open if asked)
- `src/clean_ae.py` / `src/clean_rtt.py` — cleaning, with comments.
- `src/build_database.py` — CSVs into SQLite. `sql/` — 3 queries (CTEs, RANK,
  window averages). `src/analysis.py` — findings.json + 5 charts; every README
  number comes from findings.json. `app.py` — Streamlit dashboard.
- `tests/test_cleaning.py` — 6 tests. `src/pyspark_example.py` — same winter
  question in PySpark; say honestly it needs Java and you have not run it in
  production, it's a learning example. Do not claim Spark experience from it.

## CV bullet (copy this)
**NHS Waiting Times Analysis (Python, pandas, SQL/SQLite, Plotly, Streamlit)** —
Built a reproducible pipeline and interactive dashboard analysing NHS England
A&E (Jan 2019–Nov 2026) and RTT elective waiting-list data (Oct 2023–Oct 2026)
for six North West trusts vs England; used SQL CTEs/window functions to rank
trusts and found local A&E four-hour performance of 51.1% vs 59.1% for England
(Nov 2026), with documented data-quality checks, tests and limitations.

## 2-minute walkthrough (practise out loud)
1. Why: "I work in healthcare and study Computer Science, so I wanted to use
   data to understand the system I work in."
2. What: data, cleaning, SQLite, SQL, charts, dashboard (above).
3. Hard part: mergers, renamed columns, RTT bands/double-counting.
4. Finding: local A&E gap + elective improvement.
5. Limit/next: can't prove why; next diagnostics data + monthly automation.

## Honest limits to state if pushed
- AI tools helped build this; you reviewed the explainer and can explain the
  pipeline, findings and caveats. If asked directly, say that plainly.
- Not yet on GitHub / not deployed publicly until you push it yourself.
