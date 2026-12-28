import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common import pct
from clean_ae import clean_frame, combine_liverpool, is_north_west
from clean_rtt import band_columns, median_from_bands, summarise_bands

def test_pct():
    assert pct(50, 100) == 50.0
    assert pct(1, 0) is None

def test_ae_old_schema_and_total_dropped():
    df = pd.DataFrame({
        "Period": ["MSitAE-JANUARY-2019"] * 2, "Org Code": ["RBL", "TOTAL"],
        "Parent Org": ["NHS ENGLAND NORTH WEST", ""], "Org name": ["Wirral", "TOTAL"],
        "Number of A&E attendances Type 1": [100, 1000],
        "Number of attendances over 4hrs Type 1": [40, 400],
        "Patients who have waited 12+ hrs from DTA to admission": [5, 50]})
    out = clean_frame(df, "2019-01")
    assert len(out) == 1 and out.iloc[0].within_4h_type1 == 60

def test_ae_booked_included():
    df = pd.DataFrame({
        "Period": ["x"], "Org Code": ["RBL"], "Parent Org": ["NHS ENGLAND NORTH WEST"],
        "Org name": ["Wirral"], "A&E attendances Type 1": [100],
        "Attendances over 4hrs Type 1": [40],
        "A&E attendances Booked Appointments Type 1": [10],
        "Attendances over 4hrs Booked Appointments Type 1": [1]})
    out = clean_frame(df, "2026-11")
    assert out.iloc[0].attendances_type1 == 110 and out.iloc[0].within_4h_type1 == 69

def test_liverpool_merge():
    base = {"month": pd.Timestamp("2019-09-01"), "provider_name_raw": "x", "parent_org": "y"}
    df = pd.DataFrame([{**base, "provider_code": "REM", "attendances_type1": 10.0},
                       {**base, "provider_code": "RQ6", "attendances_type1": 5.0}])
    out = combine_liverpool(df)
    assert len(out) == 1 and out.iloc[0].attendances_type1 == 15

def test_north_west_labels():
    assert is_north_west("NHS ENGLAND NORTH WEST ")
    assert is_north_west("NHS ENGLAND NORTH (CHESHIRE AND MERSEYSIDE)")
    assert not is_north_west("NHS ENGLAND LONDON")

def test_rtt_bands_and_median():
    cols = ["Gt 01 To 02 Weeks SUM 1", "Gt 00 To 01 Weeks SUM 1", "Gt 104 Weeks SUM 1", "Total"]
    assert band_columns(cols)[:2] == ["Gt 00 To 01 Weeks SUM 1", "Gt 01 To 02 Weeks SUM 1"]
    counts = np.zeros(105); counts[:18] = 10; counts[60] = 20
    s = summarise_bands(counts)
    assert s["incomplete_pathways"] == 200 and s["within_18_weeks"] == 180 and s["over_52_weeks"] == 20
    assert 9 < median_from_bands(counts) < 11
    assert np.isnan(median_from_bands(np.zeros(105)))
