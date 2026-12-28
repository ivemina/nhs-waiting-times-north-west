"""Compute headline findings and export 5 Plotly charts as PNGs.

Writes outputs/findings.json (every number quoted in the README comes from
here) and outputs/charts/*.png. Run after clean_ae.py and clean_rtt.py.
"""
import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs/charts"
SRC = "Source: NHS England open data (OGL v3.0), downloaded 23 Dec 2026"

def agg_pct(df, num, den):
    return round(100 * df[num].sum() / df[den].sum(), 1)

def series(df, mask_col=None):
    d = df if mask_col is None else df[df[mask_col]]
    g = d.groupby("month").apply(lambda x: 100 * x.within_4h_type1.sum() / x.attendances_type1.sum(),
                                 include_groups=False)
    return g.rename("pct").reset_index()

def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    ae = pd.read_csv(ROOT / "data/processed/ae_clean.csv", parse_dates=["month"])
    rtt = pd.read_csv(ROOT / "data/processed/rtt_clean.csv", parse_dates=["month"])
    ae["is_local"] = ae["is_local"].astype(bool); ae["is_north_west"] = ae["is_north_west"].astype(bool)
    rtt["is_local"] = rtt["is_local"].astype(bool); rtt["is_north_west"] = rtt["is_north_west"].astype(bool)
    latest_ae, latest_rtt = ae.month.max(), rtt.month.max()
    local_ae = ae[(ae.month == latest_ae) & ae.is_local]
    eng_ae = ae[ae.month == latest_ae]; nw_ae = eng_ae[eng_ae.is_north_west]
    nov19_local = ae[(ae.month == "2019-11-01") & ae.is_local]
    nov19_eng = ae[ae.month == "2019-11-01"]
    # winter + demeaned correlation (local trusts, 2023+ for winter)
    loc = ae[ae.is_local].copy()
    recent = loc[loc.month >= "2023-01-01"].copy()
    recent["winter"] = recent.month.dt.month.isin([12, 1, 2])
    winter = {str(k): agg_pct(v, "within_4h_type1", "attendances_type1")
              for k, v in recent.groupby("winter")}
    for c in ["attendances_type1", "pct_within_4h_type1"]:
        loc[c + "_dm"] = loc[c] - loc.groupby("provider_code")[c].transform("mean")
    corr = round(loc[["attendances_type1_dm", "pct_within_4h_type1_dm"]].corr().iloc[0, 1], 2)
    # RTT
    tot = rtt[rtt.treatment_function_code == "C_999"]
    def rtt_agg(month, mask=None):
        d = tot[tot.month == month]
        if mask: d = d[d[mask]]
        return {"pathways": int(d.incomplete_pathways.sum()),
                "pct_within_18": agg_pct(d, "within_18_weeks", "incomplete_pathways"),
                "over_52": int(d.over_52_weeks.sum())}
    first_rtt = rtt.month.min()
    findings = {
        "ae_latest_month": f"{latest_ae:%B %Y}", "rtt_latest_month": f"{latest_rtt:%B %Y}",
        "ae_local_pct_latest": agg_pct(local_ae, "within_4h_type1", "attendances_type1"),
        "ae_england_pct_latest": agg_pct(eng_ae, "within_4h_type1", "attendances_type1"),
        "ae_nw_pct_latest": agg_pct(nw_ae, "within_4h_type1", "attendances_type1"),
        "ae_local_pct_nov2019": agg_pct(nov19_local, "within_4h_type1", "attendances_type1"),
        "ae_england_pct_nov2019": agg_pct(nov19_eng, "within_4h_type1", "attendances_type1"),
        "ae_local_attendances_latest": int(local_ae.attendances_type1.sum()),
        "ae_local_12plus_latest": int(local_ae.waits_12plus_dta.sum()),
        "ae_england_12plus_latest": int(eng_ae.waits_12plus_dta.sum()),
        "winter_pct_2023plus": winter.get("True"), "nonwinter_pct_2023plus": winter.get("False"),
        "demeaned_corr_attendance_performance": corr,
        "rtt_local_latest": rtt_agg(latest_rtt, "is_local"),
        "rtt_england_reported_latest": rtt_agg(latest_rtt),
        "rtt_nw_latest": rtt_agg(latest_rtt, "is_north_west"),
        "rtt_local_first": rtt_agg(first_rtt, "is_local"),
        "rtt_england_first": rtt_agg(first_rtt),
        "rtt_first_month": f"{first_rtt:%B %Y}",
    }
    (ROOT / "outputs/findings.json").write_text(json.dumps(findings, indent=2))
    print(json.dumps(findings, indent=2))

    # Chart 1: A&E trend local trusts vs England
    eng = series(ae); eng["group"] = "England"
    parts = [eng]
    for code, d in loc.groupby("provider_code"):
        s = series(d); s["group"] = d.provider_name.iloc[0]; parts.append(s)
    trend = pd.concat(parts)
    fig = px.line(trend, x="month", y="pct", color="group",
                  title="Most local trusts now sit well below England on A&E 4-hour performance",
                  labels={"pct": "% within 4 hours (Type 1)", "month": ""})
    fig.add_hline(y=95, line_dash="dash", annotation_text="95% standard")
    fig.update_layout(annotations=[dict(text=SRC, xref="paper", yref="paper", x=0.01, y=-0.14, showarrow=False, font_size=10)])
    fig.write_image(CHARTS / "01_ae_trend.png", width=1100, height=600, scale=2)

    # Chart 2: latest month ranked bars + England/NW
    bars = local_ae[["provider_name", "pct_within_4h_type1"]].rename(
        columns={"provider_name": "group", "pct_within_4h_type1": "pct"})
    bars = pd.concat([bars, pd.DataFrame([
        {"group": "North West", "pct": findings["ae_nw_pct_latest"]},
        {"group": "England", "pct": findings["ae_england_pct_latest"]}])]).sort_values("pct")
    fig = px.bar(bars, x="pct", y="group", orientation="h", text="pct",
                 title=f"Every local trust was below England in {findings['ae_latest_month']}",
                 labels={"pct": "% within 4 hours (Type 1)", "group": ""})
    fig.update_traces(texttemplate="%{text:.1f}%")
    fig.update_layout(annotations=[dict(text=SRC, xref="paper", yref="paper", x=0.01, y=-0.16, showarrow=False, font_size=10)])
    fig.write_image(CHARTS / "02_ae_latest_ranked.png", width=1100, height=600, scale=2)

    # Chart 3: attendances vs performance scatter, winter highlighted
    sc = loc.copy(); sc["season"] = sc.month.dt.month.isin([12, 1, 2]).map({True: "Winter", False: "Rest of year"})
    fig = px.scatter(sc, x="attendances_type1", y="pct_within_4h_type1", color="season",
                     hover_name="provider_name", opacity=0.55,
                     title="Busier months tend to mean worse 4-hour performance",
                     labels={"attendances_type1": "Type 1 attendances in month",
                             "pct_within_4h_type1": "% within 4 hours"})
    fig.update_layout(annotations=[dict(text=SRC, xref="paper", yref="paper", x=0.01, y=-0.14, showarrow=False, font_size=10)])
    fig.write_image(CHARTS / "03_pressure_scatter.png", width=1100, height=600, scale=2)

    # Chart 4: RTT % within 18 weeks, local aggregate vs England reported
    rows = []
    for month, d in tot.groupby("month"):
        rows.append({"month": month, "group": "England (reported)",
                     "pct": 100 * d.within_18_weeks.sum() / d.incomplete_pathways.sum()})
        dl = d[d.is_local]
        rows.append({"month": month, "group": "Six local trusts",
                     "pct": 100 * dl.within_18_weeks.sum() / dl.incomplete_pathways.sum()})
    fig = px.line(pd.DataFrame(rows), x="month", y="pct", color="group",
                  title="Elective waits are improving, but far from the 92% standard",
                  labels={"pct": "% waiting 18 weeks or less", "month": ""})
    fig.add_hline(y=92, line_dash="dash", annotation_text="92% standard")
    fig.update_layout(annotations=[dict(text=SRC, xref="paper", yref="paper", x=0.01, y=-0.14, showarrow=False, font_size=10)])
    fig.write_image(CHARTS / "04_rtt_trend.png", width=1100, height=600, scale=2)

    # Chart 5: >52 week waits by local trust, first vs latest RTT month
    comp = tot[(tot.is_local) & (tot.month.isin([first_rtt, latest_rtt]))].copy()
    comp["period"] = comp.month.dt.strftime("%b %Y")
    fig = px.bar(comp.sort_values("over_52_weeks"), x="over_52_weeks", y="provider_name",
                 color="period", orientation="h", barmode="group",
                 title="Waits over a year have fallen sharply at every local trust",
                 labels={"over_52_weeks": "Pathways waiting >52 weeks", "provider_name": ""})
    fig.update_layout(annotations=[dict(text=SRC, xref="paper", yref="paper", x=0.01, y=-0.16, showarrow=False, font_size=10)])
    fig.write_image(CHARTS / "05_long_waits_by_trust.png", width=1100, height=600, scale=2)
    print("Charts written to", CHARTS)

if __name__ == "__main__":
    main()
