"""
Yahoo price download with a saved cache, plus month-end history counts.

Why a cache:
  Every downloaded price series is saved as one CSV per ticker in data/raw/yahoo_prices/.
  On a rerun the saved file is used, so results don't change when Yahoo data changes
  and the notebook can run without internet once everything is saved.

Set refresh=True in config.yaml only when you deliberately want fresh downloads.
"""
import time
from datetime import date
from pathlib import Path

import pandas as pd


def month_end_freq():
    """pandas >= 2.2 uses 'ME' for month-end; older versions use 'M'."""
    try:
        pd.date_range("2020-01-01", periods=2, freq="ME")
        return "ME"
    except ValueError:
        return "M"


ME = month_end_freq()


def yahoo_candidates(source_ticker, ca_suffixes=(".TO", ".NE")):
    """'HSUV/U CN' -> ['HSUV-U.TO', 'HSUV-U.NE'] ; 'VEA US' -> ['VEA']"""
    sym, exch = source_ticker.rsplit(" ", 1)
    sym = sym.replace("/", "-")
    if exch == "CN":
        return [sym + s for s in ca_suffixes]
    if exch == "US":
        return [sym]
    return []


def _yf_download(yt, start, end, auto_adjust):
    """Default downloader: daily adjusted close from yfinance."""
    import yfinance as yf  # imported here so offline reruns don't need it
    px = yf.download(yt, start=start, end=end, auto_adjust=auto_adjust, progress=False, threads=False)
    if px is None or px.empty:
        return pd.Series(dtype=float)
    close = px["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    return close.dropna()


def _yf_currency(yt):
    """Trading currency reported by Yahoo, or None."""
    try:
        import yfinance as yf
        return yf.Ticker(yt).fast_info["currency"]
    except Exception:
        return None


class PriceStore:
    """Gets daily prices for a source ticker, using the saved cache first."""

    def __init__(self, cache_dir, start, end, auto_adjust=True, ca_suffixes=(".TO", ".NE"),
                 refresh=False, pause=0.3, batch_size=50, batch_pause=2.0,
                 downloader=None, currency_fn=None):
        self.dir = Path(cache_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.start, self.end, self.auto_adjust = start, end, auto_adjust
        self.ca_suffixes, self.refresh = tuple(ca_suffixes), refresh
        self.pause, self.batch_size, self.batch_pause = pause, batch_size, batch_pause
        self.download = downloader or _yf_download
        self.currency = currency_fn or _yf_currency
        self.n_downloads = 0
        # Tickers that returned no data, and Yahoo currencies, are saved too

        self.failed_path = self.dir / "_no_data.csv"
        self.meta_path = self.dir / "_yahoo_currency.csv"
        self.failed = set(pd.read_csv(self.failed_path)["yahoo_ticker"]) if self.failed_path.exists() else set()
        self.meta = (pd.read_csv(self.meta_path).set_index("yahoo_ticker")["yahoo_currency"].to_dict()
                     if self.meta_path.exists() else {})

    # --- cache helpers
    def _path(self, yt):
        return self.dir / f"{yt.replace('/', '_')}.csv"

    def _save_state(self):
        pd.DataFrame({"yahoo_ticker": sorted(self.failed)}).to_csv(self.failed_path, index=False)
        pd.DataFrame({"yahoo_ticker": list(self.meta), "yahoo_currency": list(self.meta.values())}).to_csv(
            self.meta_path, index=False)

    def _throttle(self):
        """Short pause after each download, longer pause after each batch."""
        self.n_downloads += 1
        time.sleep(self.pause)
        if self.n_downloads % self.batch_size == 0:
            time.sleep(self.batch_pause)

    def _load_or_download(self, yt):
        path = self._path(yt)
        if path.exists() and not self.refresh:
            s = pd.read_csv(path, parse_dates=["date"]).set_index("date")["close_adj"]
            return s, "cache"
        if yt in self.failed and not self.refresh:
            return pd.Series(dtype=float), "cache (no data)"
        try:
            s = self.download(yt, self.start, self.end, self.auto_adjust)
        except Exception:
            s = pd.Series(dtype=float)
        self._throttle()
        if s.empty:
            self.failed.add(yt)
        else:
            self.failed.discard(yt)
            s.index = pd.to_datetime(s.index).tz_localize(None) if getattr(s.index, "tz", None) else pd.to_datetime(s.index)
            s.rename_axis("date").rename("close_adj").to_frame().to_csv(path)
        return s, "downloaded"

    def get(self, source_ticker):
        """Try each Yahoo candidate in turn (.TO then .NE for Canada). Returns a dict."""
        tried, source = [], ""
        close, used = pd.Series(dtype=float), None
        for yt in yahoo_candidates(source_ticker, self.ca_suffixes):
            tried.append(yt)
            close, source = self._load_or_download(yt)
            if not close.empty:
                used = yt
                break
        if used and (used not in self.meta or self.refresh):
            self.meta[used] = self.currency(used)
        self._save_state()
        return {"source_ticker": source_ticker, "yahoo_ticker": used, "tried": " | ".join(tried),
                "price_source": source, "close": close,
                "yahoo_currency": self.meta.get(used) if used else None}


def month_end_table(close, first_me, last_me, max_stale_days=7):
    """Last price of each calendar month in the window, on a COMPLETE monthly calendar
    (missing months stay as gaps), with the actual last trading date.
    A month-end price is withheld (set to missing) if the last trade is more than max_stale_days
    calendar days before month-end, so an old price can't pose as a month-end level."""
    cal = pd.date_range(first_me, last_me, freq=ME)
    if close.empty:
        return pd.DataFrame(index=cal, data={"close_adj": float("nan"), "last_trade_date": pd.NaT,
                                             "stale_price_withheld": False})
    c = close.sort_index()
    last_price = c.resample(ME).last()
    last_date = c.index.to_series().resample(ME).last()
    out = pd.DataFrame({"close_adj": last_price, "last_trade_date": last_date}).reindex(cal)
    out.index.name = "month_end"
    lag_days = (out.index.to_series() - pd.to_datetime(out["last_trade_date"])).dt.days
    stale = (lag_days > max_stale_days).fillna(False).astype(bool)      # missing month = not stale, just missing
    out["stale_price_withheld"] = stale
    out.loc[stale, "close_adj"] = float("nan")   # keep last_trade_date for tracing
    return out


def history_stats(close, first_me, last_me, max_stale_days=7):
    """Counts used for the selection rule. A valid return needs prices in two consecutive months.
    Uses the same staleness rule as the return calculation (Part 3)."""
    t = month_end_table(close, first_me, last_me, max_stale_days)
    has = t["close_adj"].notna()
    valid_returns = int((has & has.shift(1, fill_value=False)).sum())
    first = t.index[has.argmax()] if has.any() else pd.NaT
    return {
        "n_month_ends": int(has.sum()),
        "n_valid_returns": valid_returns,
        "first_month_end": first.date() if pd.notna(first) else None,
        "n_gap_months": int((~has[first:]).sum()) if has.any() else None,  # gaps after the first price
        "n_stale_withheld": int(t["stale_price_withheld"].sum()),
    }


def load_cached(cache_dir, yahoo_ticker):
    """Read one saved daily price file (no download). Returns an empty Series if missing."""
    path = Path(cache_dir) / f"{yahoo_ticker.replace('/', '_')}.csv"
    if not path.exists():
        return pd.Series(dtype=float)
    return pd.read_csv(path, parse_dates=["date"]).set_index("date")["close_adj"]
