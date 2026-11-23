"""
Safe file helpers shared by the notebook parts.
"""
import sys

import pandas as pd

# Excel on Mac saves plain "CSV" in Mac Roman; on Windows in cp1252. UTF-8 is what we want.
# The likely encoding for this computer is tried first, so curly quotes in notes come through correctly.
_FALLBACK_ENCODINGS = (("utf-8-sig", "mac_roman", "cp1252") if sys.platform == "darwin"
                       else ("utf-8-sig", "cp1252", "mac_roman"))


def read_csv_safe(path, **kwargs):
    """Read a CSV that may have been saved by Excel in a non-UTF-8 encoding.
    Tries UTF-8 first; if that fails, tries the common Excel encodings and prints a warning."""
    last_err = None
    for enc in _FALLBACK_ENCODINGS:
        try:
            df = pd.read_csv(path, encoding=enc, **kwargs)
            if enc != "utf-8-sig":
                print(f"NOTE: {path.name} is not UTF-8 (read as {enc}). Re-save it as 'CSV UTF-8' when convenient.")
            return df
        except UnicodeDecodeError as e:
            last_err = e
    raise last_err


def check_id_map(id_map: pd.DataFrame, expected_n=None):
    """Stop with a clear message if the fund_id map has duplicate tickers or IDs."""
    dup_t = id_map[id_map["source_ticker"].duplicated(keep=False)]
    dup_i = id_map[id_map["fund_id"].duplicated(keep=False)]
    assert dup_t.empty and dup_i.empty, (
        "fund_id_map.csv has duplicates. Fix: keep the first row of each ticker "
        f"(drop_duplicates('source_ticker', keep='first')) and rerun.\n{pd.concat([dup_t, dup_i]).drop_duplicates()}")
    if expected_n is not None and len(id_map) != expected_n:
        print(f"NOTE: fund_id map has {len(id_map)} IDs, expected {expected_n}. Extra IDs are unused and harmless.")
