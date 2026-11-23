"""
Look-through sector weights for stock-holding funds.

Source: Yahoo Finance funds_data (Morningstar sector scheme), saved as dated snapshots in data/raw/,
the same way as prices, so reruns are offline and reproducible. Yahoo does not report an as-of date,
so the download date is used.
"""
import time
from pathlib import Path

import pandas as pd

# Yahoo key -> (label, catalogue column). Morningstar scheme, NOT GICS.
SECTORS = {
    "technology": ("Technology", "sector_technology"),
    "financial_services": ("Financial Services", "sector_financial_services"),
    "healthcare": ("Healthcare", "sector_healthcare"),
    "industrials": ("Industrials", "sector_industrials"),
    "consumer_cyclical": ("Consumer Cyclical", "sector_consumer_cyclical"),
    "consumer_defensive": ("Consumer Defensive", "sector_consumer_defensive"),
    "communication_services": ("Communication Services", "sector_communication_services"),
    "energy": ("Energy", "sector_energy"),
    "basic_materials": ("Basic Materials", "sector_basic_materials"),
    "utilities": ("Utilities", "sector_utilities"),
    "realestate": ("Real Estate", "sector_real_estate"),
    "other": ("Other / unclassified", "sector_other"),   # only from manual entries
}

# GICS names (issuer factsheets) -> Yahoo keys, for manual entries
GICS_TO_YAHOO = {
    "Information Technology": "technology", "Financials": "financial_services", "Health Care": "healthcare",
    "Industrials": "industrials", "Consumer Discretionary": "consumer_cyclical", "Consumer Staples": "consumer_defensive",
    "Communication Services": "communication_services", "Energy": "energy", "Materials": "basic_materials",
    "Utilities": "utilities", "Real Estate": "realestate", "Other": "other", "Cash": "cash",
}


def latest_snapshot(raw_dir, prefix):
    """Newest dated snapshot file, or None."""
    files = sorted(Path(raw_dir).glob(f"{prefix}_*.csv"))
    return files[-1] if files else None


def _funds_data(ticker):
    import yfinance as yf                         # imported only when downloading
    return yf.Ticker(ticker).funds_data


def download_sector_weights(funds, pause=0.5):
    """One row per fund and sector; funds = DataFrame with fund_id, yahoo_ticker."""
    rows = []
    for f in funds.itertuples():
        try:
            sw = _funds_data(f.yahoo_ticker).sector_weightings or {}
        except Exception:                         # no fund data on Yahoo
            sw = {}
        rows += [{"fund_id": f.fund_id, "yahoo_ticker": f.yahoo_ticker, "sector_yahoo": k, "weight": v}
                 for k, v in sw.items()]
        time.sleep(pause)
    return pd.DataFrame(rows, columns=["fund_id", "yahoo_ticker", "sector_yahoo", "weight"])


def download_asset_classes(funds, pause=0.5):
    """Stock / bond / cash split per fund."""
    rows = []
    for f in funds.itertuples():
        try:
            ac = _funds_data(f.yahoo_ticker).asset_classes or {}
        except Exception:
            ac = {}
        rows.append({"fund_id": f.fund_id, "yahoo_ticker": f.yahoo_ticker, **ac})
        time.sleep(pause)
    return pd.DataFrame(rows)


def load_or_download(funds, raw_dir, today, refresh=False, pause=0.5):
    """Use the newest saved snapshots; download (and save) only if a snapshot is missing or refresh=True."""
    out = {}
    for prefix, fn in (("yahoo_sector_weights", download_sector_weights),
                       ("yahoo_asset_classes", download_asset_classes)):
        path = None if refresh else latest_snapshot(raw_dir, prefix)
        if path is None:
            df = fn(funds, pause).assign(download_date=today)
            path = Path(raw_dir) / f"{prefix}_{today}.csv"
            df.to_csv(path, index=False)
            print(f"Downloaded and saved: {path.name}")
        out[prefix] = (pd.read_csv(path), path.name)
    return out
