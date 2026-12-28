"""Streamlit dashboard: NHS waiting times in the North West.
Run: streamlit run app.py  (reads data/processed/*.csv)
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="NHS waiting times in the North West", layout="wide")
st.title("How long are people waiting?")
st.caption("NHS A&E and elective (RTT) waiting times for six trusts near Birkenhead and Chester, "
           "vs North West and England. Source: NHS England open data (OGL v3.0), downloaded 23 Dec 2026.")

@st.cache_data
def load():
    ae = pd.read_csv(ROOT / "data/processed/ae_clean.csv", parse_dates=["month"])
    rtt = pd.read_csv(ROOT / "data/processed/rtt_clean.csv", parse_dates=["month"])
    for df in (ae, rtt):
        df["is_local"] = df["is_local"].astype(bool)
        df["is_north_west"] = df["is_north_west"].astype(bool)
    return ae, rtt

ae, rtt = load()
latest_ae, latest_rtt = ae.month.max(), rtt.month.max()
local_ae = ae[(ae.month == latest_ae) & ae.is_local]
eng_ae = ae[ae.month == latest_ae]
tot = rtt[rtt.treatment_function_code == "C_999"]
local_rtt = tot[(tot.month == latest_rtt) & tot.is_local]

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"Local A&E within 4h ({latest_ae:%b %Y})",
          f"{100*local_ae.within_4h_type1.sum()/local_ae.attendances_type1.sum():.1f}%",
          f"England {100*eng_ae.within_4h_type1.sum()/eng_ae.attendances_type1.sum():.1f}%")
c2.metric("Local 12h+ waits after decision to admit", f"{int(local_ae.waits_12plus_dta.sum()):,}")
c3.metric(f"Local RTT waiting list ({latest_rtt:%b %Y})", f"{int(local_rtt.incomplete_pathways.sum()):,} pathways")
c4.metric("Local RTT within 18 weeks",
          f"{100*local_rtt.within_18_weeks.sum()/local_rtt.incomplete_pathways.sum():.1f}%",
          f"{int(local_rtt.over_52_weeks.sum()):,} waiting >52 weeks")

st.header("A&E four-hour performance (Type 1)")
trusts = sorted(ae.loc[ae.is_local, "provider_name"].unique())
selected = st.multiselect("Local trusts", trusts, default=trusts)
start, end = st.slider("Date range", min_value=ae.month.min().to_pydatetime(),
                       max_value=ae.month.max().to_pydatetime(),
                       value=(ae.month.min().to_pydatetime(), ae.month.max().to_pydatetime()),
                       format="MMM YYYY")
plot = ae[ae.is_local & ae.provider_name.isin(selected) & ae.month.between(start, end)]
fig = px.line(plot, x="month", y="pct_within_4h_type1", color="provider_name",
              labels={"pct_within_4h_type1": "% within 4 hours (Type 1)", "month": ""})
eng = (ae.groupby("month").apply(lambda x: 100*x.within_4h_type1.sum()/x.attendances_type1.sum(),
                                 include_groups=False).rename("pct").reset_index())
eng = eng[eng.month.between(start, end)]
fig.add_scatter(x=eng.month, y=eng.pct, name="England", line=dict(width=3, dash="dot"))
fig.add_hline(y=95, line_dash="dash", annotation_text="95% standard")
st.plotly_chart(fig, use_container_width=True)

st.header("Elective waiting list (RTT incomplete pathways)")
rows = []
for month, d in tot.groupby("month"):
    rows.append({"month": month, "group": "England (reported)",
                 "pct": 100*d.within_18_weeks.sum()/d.incomplete_pathways.sum()})
    dl = d[d.is_local]
    rows.append({"month": month, "group": "Six local trusts",
                 "pct": 100*dl.within_18_weeks.sum()/dl.incomplete_pathways.sum()})
fig2 = px.line(pd.DataFrame(rows), x="month", y="pct", color="group",
               labels={"pct": "% waiting 18 weeks or less", "month": ""})
fig2.add_hline(y=92, line_dash="dash", annotation_text="92% standard")
st.plotly_chart(fig2, use_container_width=True)

st.header("Longest waits by specialty (local trusts, latest month)")
spec = (rtt[(rtt.month == latest_rtt) & rtt.is_local & (rtt.treatment_function_code != "C_999")]
        .groupby("treatment_function")[["incomplete_pathways", "over_52_weeks"]].sum()
        .sort_values("over_52_weeks", ascending=False).head(10).reset_index())
st.dataframe(spec, use_container_width=True, hide_index=True)

st.header("Methods and caveats")
st.markdown("""
- **A&E:** Type 1 (major, consultant-led) departments only, including booked appointments
  from August 2020, matching NHS England headline performance. Within-4-hours is derived
  as attendances minus attendances over 4 hours. Liverpool trusts were combined before
  their October 2019 merger. The 12-hour figure starts at decision to admit, not arrival.
- **RTT:** incomplete pathways (still waiting) at month end, summed across commissioners
  to provider level. Pathways are not people. England here is provider-reported and
  excludes estimates for missing trusts, so it differs slightly from the headline figure.
- Trust names/footprints changed (St Helens & Knowsley 2023, Warrington & Halton 2026);
  treat those series as having breaks. Correlation is not causation: staffing, beds and
  discharge delays are not in this dataset.
- Data: NHS England A&E Attendances and Emergency Admissions (Jan 2019-Nov 2026) and
  RTT Waiting Times (Oct 2023-Oct 2026), Open Government Licence v3.0, downloaded 23 Dec 2026.
""")
