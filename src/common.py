"""Shared constants: local trusts and standardised names."""
LOCAL_TRUSTS = {
    "RBL": "Wirral University Teaching Hospital",
    "REM": "Liverpool University Hospitals",
    "RJR": "Countess of Chester Hospital",
    "RWW": "Warrington and Halton / North Cheshire and Mersey",
    "RBT": "Mid Cheshire Hospitals",
    "RBN": "St Helens and Knowsley / Mersey and West Lancashire",
}
def pct(numerator, denominator):
    """Percentage, or None if denominator is 0/missing. Never divide by zero silently."""
    if denominator in (0, None) or denominator != denominator:  # NaN check
        return None
    return 100.0 * numerator / denominator
