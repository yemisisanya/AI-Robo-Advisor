"""Fund selection: filters, building-block suggestions and basket checks.

The optimizer never sees the whole universe. The funnel is:

    99 eligible funds  ->  client filters  ->  one fund per building block  ->  4 to 10 funds

Building blocks ("slots") are defined by simple rules on catalogue fields, so they are easy to read
and to change. Within a slot, funds are ranked: reliable prices, ESG (if preferred), Canadian listing,
passive, full history, lower fee, larger fund.
Look-alike funds (same index, or returns correlation >= 0.98) count as one choice.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import pandas as pd
from pydantic import BaseModel, Field

from app.core.data import MarketData
from app.core.profiles import RiskLevel, get_persona


# ------------------------------------------------------------------------------------------------
# Filters
# ------------------------------------------------------------------------------------------------
class FundFilters(BaseModel):
    """Client preferences. Every field is optional; empty means 'no preference'."""

    asset_classes: list[str] | None = Field(None, description="e.g. ['Equity', 'Fixed Income']")
    regions: list[str] | None = Field(None, description="Keep only these regions, e.g. ['Canada', 'US']")
    exclude_regions: list[str] | None = Field(None, description="Drop these regions")
    cad_only: bool = Field(False, description="Only funds that trade in Canadian dollars")
    hedged: bool | None = Field(None, description="True = hedged only, False = unhedged only")
    esg_only: bool = Field(False, description="Only funds tagged ESG")
    esg_preferred: bool = Field(False, description="Rank ESG funds first where they exist")
    exclude_sector_theme: bool = Field(False, description="Drop sector and thematic funds")
    exclude_sectors: list[str] | None = Field(
        None, description="e.g. ['Financials']; matches sector_focus or top_sector"
    )
    max_fee: float | None = Field(None, description="Maximum expense ratio as a decimal (0.0025 = 0.25%)")
    passive_only: bool = Field(False, description="Only index-tracking funds")
    exclude_crypto: bool = Field(False, description="Drop funds with crypto exposure")
    search: str | None = Field(None, description="Free text matched against ticker and name")


def _region_matches(region: str, wanted: list[str]) -> bool:
    # 'Canada (likely)' should match 'Canada'.
    base = str(region).replace(" (likely)", "")
    return any(w.lower() == base.lower() or w.lower() == str(region).lower() for w in wanted)


def apply_filters(funds: pd.DataFrame, f: FundFilters | None) -> pd.DataFrame:
    """Return the rows of ``funds`` that pass the filters."""
    if f is None:
        return funds
    out = funds
    if f.asset_classes:
        out = out[out["asset_class"].isin(f.asset_classes)]
    if f.regions:
        out = out[out["region"].map(lambda r: _region_matches(r, f.regions))]
    if f.exclude_regions:
        out = out[~out["region"].map(lambda r: _region_matches(r, f.exclude_regions))]
    if f.cad_only:
        out = out[out["trading_ccy"].eq("CAD")]
    if f.hedged is True:
        out = out[out["hedge_policy"].eq("Hedged")]
    elif f.hedged is False:
        out = out[~out["hedge_policy"].eq("Hedged")]
    if f.esg_only:
        out = out[out["strategy_tags"].str.contains("ESG", na=False)]
    if f.exclude_sector_theme:
        out = out[~out["is_sector_theme"]]
    if f.exclude_sectors:
        wanted = {s.lower() for s in f.exclude_sectors}
        out = out[~(out["sector_focus"].str.lower().isin(wanted) | out["top_sector"].str.lower().isin(wanted))]
    if f.max_fee is not None:
        out = out[out["expense_ratio"].le(f.max_fee)]
    if f.passive_only:
        out = out[out["management_style"].str.startswith("Passive", na=False)]
    if f.exclude_crypto:
        out = out[~out["other_exposure"].str.contains("Crypto", case=False, na=False)]
    if f.search:
        q = f.search.lower()
        out = out[
            out.index.str.lower().str.contains(q, regex=False) | out["name"].str.lower().str.contains(q, regex=False)
        ]
    return out


def merge_filters(base: FundFilters | None, extra: dict) -> FundFilters:
    """Combine the client's filters with a persona's (client values win where both are set)."""
    data = dict(extra)
    if base is not None:
        data.update({k: v for k, v in base.model_dump().items() if v not in (None, False, [])})
    return FundFilters(**data)


# ------------------------------------------------------------------------------------------------
# Building blocks
# ------------------------------------------------------------------------------------------------
def _broad(df: pd.DataFrame) -> pd.Series:
    return df["sector_focus"].eq("Diversified") & df["theme_tags"].eq("No specific theme") & ~df["is_sector_theme"]


def _region(df: pd.DataFrame, *names: str) -> pd.Series:
    return df["region"].str.replace(" (likely)", "", regex=False).isin(names)


@dataclass(frozen=True)
class Slot:
    key: str
    label: str
    rule: Callable[[pd.DataFrame], pd.Series]


SLOTS: dict[str, Slot] = {
    s.key: s
    for s in [
        Slot(
            "ca_equity",
            "Canadian equity",
            lambda d: (
                d["asset_class"].eq("Equity")
                & _region(d, "Canada")
                & _broad(d)
                & d["strategy_tags"].str.contains("Broad index", na=False)
            ),
        ),
        Slot(
            "us_equity",
            "US equity",
            lambda d: (
                d["asset_class"].eq("Equity")
                & _region(d, "US")
                & _broad(d)
                & ~d["name"].str.contains("NASDAQ", case=False)
            ),
        ),
        Slot(
            "intl_equity",
            "International developed equity",
            lambda d: d["asset_class"].eq("Equity") & _region(d, "Intl Developed") & _broad(d),
        ),
        Slot(
            "em_equity",
            "Emerging markets equity",
            lambda d: d["asset_class"].eq("Equity") & _region(d, "Emerging") & _broad(d),
        ),
        # In this dataset the broad dividend funds all write covered calls (options income).
        Slot(
            "income_equity",
            "Dividend income equity",
            lambda d: d["asset_class"].eq("Equity") & d["strategy_tags"].str.contains("Dividend", na=False) & _broad(d),
        ),
        Slot(
            "ca_bonds",
            "Canadian bonds",
            lambda d: (
                d["asset_class"].eq("Fixed Income") & d["asset_subclass"].eq("Core / aggregate") & _region(d, "Canada")
            ),
        ),
        Slot(
            "global_bonds",
            "Global bonds (CAD-hedged)",
            lambda d: (
                d["asset_class"].eq("Fixed Income")
                & d["asset_subclass"].isin(["Core / aggregate", "Government"])
                & _region(d, "US", "Global", "Global ex-US")
                & d["hedge_policy"].eq("Hedged")
            ),
        ),
        Slot(
            "inflation_bonds",
            "Inflation-linked bonds",
            lambda d: d["asset_class"].eq("Fixed Income") & d["asset_subclass"].eq("Inflation-linked"),
        ),
        Slot(
            "short_bonds",
            "Short-term bonds (CAD)",
            lambda d: (
                d["asset_class"].eq("Fixed Income")
                & d["term_bucket"].isin(["Short", "Ultra-short"])
                & d["trading_ccy"].eq("CAD")
                & d["hedge_policy"].ne("Unhedged (likely)")
            ),
        ),
        Slot("cash", "Cash (CAD)", lambda d: d["asset_class"].eq("Cash") & d["trading_ccy"].eq("CAD")),
    ]
}


def _rank(df: pd.DataFrame, esg_preferred: bool) -> pd.DataFrame:
    """Order candidates within a slot.

    Priority: reliable prices, ESG (if wanted), Canadian listing (the clients are Canadian),
    passive, full history, lower fee, larger fund.
    """
    ranked = df.assign(
        _clean=df["stale_months"].lt(2),
        _cad=df["listing_exchange"].eq("CN") & df["trading_ccy"].eq("CAD"),
        _esg=df["strategy_tags"].str.contains("ESG", na=False) if esg_preferred else False,
        _passive=df["management_style"].str.startswith("Passive", na=False),
        _full=df["n_months"].ge(60),
    )
    return ranked.sort_values(
        ["_clean", "_esg", "_cad", "_passive", "_full", "expense_ratio", "aum_usd_m"],
        ascending=[False, False, False, False, False, True, False],
    )


@dataclass
class Suggestion:
    tickers: list[str]
    picks: list[dict]  # one entry per slot, with the reason
    skipped_slots: list[dict] = field(default_factory=list)
    candidates_considered: int = 0


def suggest(
    data: MarketData, level: RiskLevel, filters: FundFilters | None = None, persona: str | None = None
) -> Suggestion:
    """Pick one fund per building block for this risk level, persona and filters."""
    p = get_persona(persona)
    f = merge_filters(filters, p.filters if p else {})
    pool = apply_filters(data.funds[data.funds["eligible"]], f)
    slot_keys = list(dict.fromkeys(level.slots + (p.extra_slots if p else ())))

    picks, skipped, used_groups = [], [], set()
    for key in slot_keys:
        slot = SLOTS[key]
        candidates = pool[slot.rule(pool)]
        candidates = candidates[~candidates["lookalike_group"].isin(used_groups)]
        if candidates.empty:
            skipped.append({"slot": key, "label": slot.label, "reason": "No eligible fund matches your filters."})
            continue
        best = _rank(candidates, f.esg_preferred).iloc[0]
        used_groups.add(best["lookalike_group"])
        picks.append(
            {
                "slot": key,
                "slot_label": slot.label,
                "ticker": best.name,
                "name": best["name"],
                "expense_ratio": float(best["expense_ratio"]),
                "reason": _pick_reason(best, len(candidates)),
            }
        )
    return Suggestion(
        tickers=[p["ticker"] for p in picks],
        picks=picks,
        skipped_slots=skipped,
        candidates_considered=len(pool),
    )


def _pick_reason(row: pd.Series, n: int) -> str:
    style = "index fund" if str(row["management_style"]).startswith("Passive") else "fund"
    fee = f"{row['expense_ratio'] * 100:.2f}%"
    reason = (
        f"The only eligible {style} in this building block (fee {fee})."
        if n == 1
        else f"Best of {n} candidates: {style}, {row['n_months']} months of history, fee {fee}."
    )
    if "Covered call" in str(row["strategy_tags"]):
        reason += " Uses covered-call options to boost income, which caps some upside."
    return reason


# ------------------------------------------------------------------------------------------------
# Basket checks (for baskets the client picks)
# ------------------------------------------------------------------------------------------------
class BasketError(ValueError):
    """The basket cannot be used (unknown or ineligible funds, too few funds)."""


@dataclass
class BasketCheck:
    tickers: list[str]
    warnings: list[str]
    removed_duplicates: list[dict]
    suggestions: list[str]


def check_basket(data: MarketData, tickers: list[str], level: RiskLevel, drop_duplicates: bool = True) -> BasketCheck:
    """Validate a client-chosen basket before optimizing."""
    resolved = {t: data.resolve(t) for t in tickers}
    unknown = [t for t, r in resolved.items() if r is None]
    if unknown:
        raise BasketError(f"Unknown tickers: {', '.join(unknown)}. GET /etfs lists the available funds.")
    tickers = list(dict.fromkeys(resolved.values()))
    funds = data.funds.loc[tickers]
    ineligible = funds.index[~funds["eligible"]].tolist()
    if ineligible:
        raise BasketError(
            f"{', '.join(ineligible)} cannot be used in a portfolio (leveraged or inverse funds are catalogue-only)."
        )

    warnings, removed = [], []
    if drop_duplicates:
        keep = []
        for _, members in funds.groupby("lookalike_group", sort=False):
            members = members.sort_values(["expense_ratio", "aum_usd_m"], ascending=[True, False])
            keep.append(members.index[0])
            for dup in members.index[1:]:
                removed.append(
                    {
                        "ticker": dup,
                        "kept": members.index[0],
                        "reason": f"{dup} behaves almost identically to {members.index[0]}, which is cheaper.",
                    }
                )
        tickers = [t for t in tickers if t in keep]
        funds = data.funds.loc[tickers]

    if len(tickers) < 2:
        raise BasketError("Select at least 2 different funds.")

    for t in tickers:
        for w in data.funds.loc[t, "data_warnings"]:
            warnings.append(f"{t}: {w}")

    suggestions = []
    defensive = funds["defensive_exposure"].max()
    if level.min_defensive > 0.1 and defensive == 0:
        suggestions.append("Add a bond or cash fund (for example ZAG.TO or CASH.TO) to match your risk level.")
    max_equity_possible = funds["equity_exposure"].max()
    if max_equity_possible < level.equity_min:
        suggestions.append(
            "Add a broad stock fund (for example XIC.TO or XAW.TO) to reach your risk level's equity share."
        )
    if funds["is_sector_theme"].all():
        suggestions.append(
            "All your funds are sector or theme funds; consider a broad-market fund for diversification."
        )
    return BasketCheck(tickers=tickers, warnings=warnings, removed_duplicates=removed, suggestions=suggestions)
