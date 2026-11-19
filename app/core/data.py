"""Load the cleaned dataset once and pre-compute everything that does not depend on a request.

Inputs (produced by the team, see ``data/README.md``):

* ``catalogue.csv``    one row per fund: labels, eligibility, fees, volatility, sector look-through
* ``returns_wide.csv`` monthly total returns in CAD, one column per fund, blanks = no valid price
* ``q4_covariance_diagnostics.csv`` reference figures used as a start-up check
* ``boc_tbill_3m_V122531.csv`` Bank of Canada 3-month T-bill yields (risk-free rate), as downloaded

Rules from the team that this module enforces:

1. Blank months stay blank. Nothing is ever filled with zero.
2. ``optimizer_eligible = No`` funds (leveraged / inverse) are catalogue-only.
3. Returns come from adjusted prices, so fees are already deducted and are never subtracted again.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import settings

log = logging.getLogger(__name__)

# Known data-quality issues that cannot be detected from the files alone (from the data audit).
MANUAL_DATA_NOTES: dict[str, str] = {
    "XBAL.TO": "Fee source link points to a different iShares fund, so the fee shown is unconfirmed.",
}

# Asset groups used by the portfolio constraints.
GROUP_BY_ASSET_CLASS = {
    "Equity": "equity",
    "Real Estate": "real_estate",
    "Fixed Income": "fixed_income",
    "Cash": "cash",
    "Commodity": "commodity",
    "Multi-Asset": "multi_asset",
}

# Columns exposed by the API for each fund (the catalogue has 111; most are audit trail).
PUBLIC_COLUMNS = [
    "ticker",
    "name",
    "issuer",
    "asset_class",
    "asset_subclass",
    "region",
    "sector_focus",
    "theme_tags",
    "strategy_tags",
    "management_style",
    "trading_ccy",
    "hedge_policy",
    "expense_ratio",
    "expense_ratio_basis",
    "aum_usd_m",
    "yield_12m",
    "vol_ann",
    "vol_bucket",
    "n_months",
    "top_sector",
    "stock_share",
    "optimizer_eligible",
    "eligibility_reason",
    "equity_exposure",
    "lookalike_group",
    "data_warnings",
]


@dataclass(eq=False)  # identity hashing, so results can be cached per loaded dataset
class MarketData:
    """Everything the engine needs, held in memory for the life of the process."""

    funds: pd.DataFrame  # catalogue indexed by ticker, plus derived columns
    returns: pd.DataFrame  # month_end x ticker, monthly decimal returns
    tbill_yields: pd.Series  # annual T-bill yield (decimal) at each month end, Oct 2021 onwards
    rf_monthly: pd.Series  # risk-free return for each return month = previous month's yield / 12
    data_as_of: str  # last month in the returns file
    symbols: dict  # exchange symbol ('XIC', 'ZUS/U') -> dataset ticker

    # ---- convenience -------------------------------------------------------------------------
    def risk_free_rate(self, as_of: pd.Timestamp | None = None, window: pd.Index | None = None) -> float:
        """Annual risk-free rate for CAPM.

        'latest': the T-bill yield known at ``as_of`` (default: the most recent month).
        'average': the mean rate earned over ``window`` (default: the whole return history).
        """
        if settings.risk_free_basis == "average":
            months = window if window is not None else self.rf_monthly.index
            return float(self.rf_monthly.loc[months].mean() * 12)
        yields = self.tbill_yields if as_of is None else self.tbill_yields.loc[:as_of]
        return float(yields.iloc[-1])

    @property
    def eligible(self) -> list[str]:
        return self.funds.index[self.funds["eligible"]].tolist()

    def has(self, ticker: str) -> bool:
        return ticker in self.funds.index

    def resolve(self, ticker: str) -> str | None:
        """Accept 'XIC.TO', 'xic', 'XIC CN', 'ZUS/U' etc. and return the dataset ticker, or None."""
        t = str(ticker).strip().upper()
        if t in self.funds.index:
            return t
        t = t.replace(" CN", "").replace(" US", "")
        if t in self.symbols:
            return self.symbols[t]
        for suffix in (".TO", ".NE"):
            if t + suffix in self.funds.index:
                return t + suffix
        return None

    def fund_record(self, ticker: str) -> dict:
        """Public view of one fund, JSON-friendly."""
        row = self.funds.loc[ticker]
        out = {}
        for col in PUBLIC_COLUMNS:
            value = ticker if col == "ticker" else row.get(col)
            out[col] = _json_value(value)
        return out


def _json_value(value):
    """Convert pandas / numpy values to plain JSON types."""
    if isinstance(value, (list, tuple)):
        return list(value)
    if value is None:
        return None
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, (np.floating,)):
        return None if np.isnan(value) else float(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if pd.isna(value):
        return None
    return value


# ------------------------------------------------------------------------------------------------
# Derived columns
# ------------------------------------------------------------------------------------------------
def _equity_exposure(row: pd.Series) -> float:
    """Share of the fund that behaves like stocks.

    Real estate is economically equity (the catalogue notes this). Balanced funds use their
    look-through stock share, so VBAL counts as ~62% equity rather than 0% or 100%.
    """
    stock_share = row.get("stock_share")
    if row["asset_class"] == "Equity":
        return float(min(stock_share, 1.0)) if pd.notna(stock_share) else 1.0
    if row["asset_class"] == "Real Estate":
        return 1.0
    if row["asset_class"] == "Multi-Asset":
        return float(min(stock_share, 1.0)) if pd.notna(stock_share) else 0.6
    return 0.0


def _defensive_exposure(row: pd.Series) -> float:
    """Share of the fund in bonds or cash (the 'cushion' that cautious profiles need)."""
    if row["asset_class"] in ("Fixed Income", "Cash"):
        return 1.0
    if row["asset_class"] == "Multi-Asset":
        return 1.0 - row["equity_exposure"]
    return 0.0


def _is_sector_or_theme(row: pd.Series) -> bool:
    return bool(
        row.get("selection_bucket") == "equity_sector_theme"
        or row.get("sector_focus") not in ("Diversified", "N.A.", None)
        or row.get("theme_tags") not in ("No specific theme", None)
    )


def _lookalike_groups(returns: pd.DataFrame, funds: pd.DataFrame, threshold: float) -> dict[str, str]:
    """Group funds that are effectively the same investment.

    Two funds join a group if their monthly returns have correlation >= ``threshold`` over at
    least 24 shared months, or if they share a specific ``exposure_key`` (e.g. 'S&P 500 | Hedged').
    Union-find keeps it linear and transitive. Group id = alphabetically first ticker.
    """
    tickers = list(returns.columns)
    parent = {t: t for t in tickers}

    def find(t: str) -> str:
        while parent[t] != t:
            parent[t] = parent[parent[t]]
            t = parent[t]
        return t

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    corr = returns.corr(min_periods=24)
    values = corr.to_numpy()
    for i in range(len(tickers)):
        for j in range(i + 1, len(tickers)):
            if values[i, j] >= threshold:
                union(tickers[i], tickers[j])

    # Specific exposure keys look like 'equity_us|S&P 500|Hedged'; bucket-only keys are too broad.
    keys = funds["exposure_key"].dropna()
    for members in keys[keys.str.contains("|", regex=False)].groupby(keys).groups.values():
        members = list(members)
        for other in members[1:]:
            union(members[0], other)

    return {t: find(t) for t in tickers}


def _data_warnings(ticker: str, row: pd.Series) -> list[str]:
    warnings = []
    if row["stale_months"] > 0:
        warnings.append(
            f"{row['stale_months']} month(s) with exactly 0% return, which usually means a stale price "
            "in the source data. Treat its statistics with some care."
        )
    if row["n_months"] < settings.short_history_months:
        warnings.append(f"Only {row['n_months']} months of history.")
    if ticker in MANUAL_DATA_NOTES:
        warnings.append(MANUAL_DATA_NOTES[ticker])
    return warnings


# ------------------------------------------------------------------------------------------------
# Loading
# ------------------------------------------------------------------------------------------------
def load_tbill_yields(path: Path) -> pd.Series:
    """Read the Bank of Canada lookup CSV as downloaded (summary lines, then 'Date,V122531').

    Returns annual yields as decimals, indexed by month end (e.g. 2021-10-31 -> 0.0013).
    """
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("Date,"))
    rows = [line.split(",") for line in lines[start + 1 :] if line.strip()]
    series = pd.Series(
        {pd.Period(month.strip(), "M").end_time.normalize(): float(value) / 100 for month, value in rows}
    ).sort_index()
    series.index.name = "month_end"
    return series


def load_market_data(data_dir: Path | None = None) -> MarketData:
    """Read the three data files and build the in-memory model. Takes well under a second."""
    data_dir = Path(data_dir or settings.data_dir)
    catalogue = pd.read_csv(data_dir / "catalogue.csv")
    returns = pd.read_csv(data_dir / "returns_wide.csv", parse_dates=["month_end"], index_col="month_end")

    funds = catalogue.set_index("yahoo_ticker", drop=False)
    funds.index.name = "ticker"
    missing = set(funds.index) ^ set(returns.columns)
    if missing:
        raise ValueError(f"Catalogue and returns disagree on these tickers: {sorted(missing)}")
    returns = returns[funds.index]  # same column order as the catalogue

    funds["eligible"] = funds["optimizer_eligible"].eq("Yes")
    funds["group"] = funds["asset_class"].map(GROUP_BY_ASSET_CLASS)
    funds["equity_exposure"] = funds.apply(_equity_exposure, axis=1)
    funds["defensive_exposure"] = funds.apply(_defensive_exposure, axis=1)
    funds["is_sector_theme"] = funds.apply(_is_sector_or_theme, axis=1)
    funds["is_leveraged"] = funds["leverage_direction"].ne("None indicated")
    funds["n_months"] = returns.count().astype(int)
    # A non-cash fund returning exactly 0.0 in a month almost always means a stale price.
    zero_months = (returns == 0.0).sum()
    funds["stale_months"] = np.where(funds["asset_class"].eq("Cash"), 0, zero_months).astype(int)
    funds["lookalike_group"] = pd.Series(_lookalike_groups(returns, funds, settings.lookalike_correlation))
    funds["data_warnings"] = [_data_warnings(t, funds.loc[t]) for t in funds.index]

    # Each month's return is compared with the yield known at the START of that month, i.e. the
    # previous month's value. The file starts one month before the returns for that reason.
    tbill = load_tbill_yields(data_dir / settings.risk_free_file)
    # Each month earns the previous month's yield. MonthEnd works on every pandas version (the "ME" alias needs 2.2+).
    next_month = tbill.copy()
    next_month.index = next_month.index + pd.offsets.MonthEnd(1)
    rf_monthly = (next_month / 12).reindex(returns.index)
    if rf_monthly.isna().any():
        missing = rf_monthly.index[rf_monthly.isna()].strftime("%Y-%m").tolist()
        raise ValueError(f"T-bill yields missing for return months: {missing}")

    data = MarketData(
        funds=funds,
        returns=returns,
        tbill_yields=tbill,
        rf_monthly=rf_monthly,
        data_as_of=returns.index.max().strftime("%Y-%m-%d"),
        symbols={str(sym).upper(): t for t, sym in funds["symbol"].items()},
    )
    _startup_check(data, data_dir)
    return data


def _startup_check(data: MarketData, data_dir: Path) -> None:
    """Compare the data against the team's reference diagnostics and log any drift."""
    path = data_dir / "q4_covariance_diagnostics.csv"
    if not path.exists():
        log.warning("No q4_covariance_diagnostics.csv found; skipping start-up check.")
        return
    expected = pd.read_csv(path).set_index("item")["value"]
    eligible = data.returns[data.eligible]
    actual = {
        "eligible_funds": len(data.eligible),
        "months": len(data.returns),
        "common_complete_months": len(eligible.dropna()),
        "full_history_funds": int((eligible.count() == len(data.returns)).sum()),
    }
    for item, value in actual.items():
        if item in expected and float(expected[item]) != float(value):
            log.warning("Data drift: %s is %s, diagnostics file says %s", item, value, expected[item])


@lru_cache(maxsize=1)
def get_market_data() -> MarketData:
    """Process-wide singleton. FastAPI calls this at start-up so the first request is fast."""
    return load_market_data()
