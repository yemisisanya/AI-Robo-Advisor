"""ETF education content (assignment Task 1) with live examples from the dataset.

Topics are Markdown files in ``content/learn`` with a small header block::

    ---
    id: what-is-an-etf
    title: What is an ETF?
    summary: One sentence for cards and quick chat answers.
    order: 1
    source: Task 1 teaching note
    ---
    Markdown body...

Edit the files to change the text; no code change is needed. Live examples are added per topic by
the functions in ``LIVE_EXAMPLES`` and always reflect the current data.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.config import settings
from app.core.data import MarketData


@dataclass(frozen=True)
class Topic:
    id: str
    title: str
    summary: str
    order: int
    source: str
    body: str


def _parse(path: Path) -> Topic:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError(f"{path.name} has no header block.")
    _, header, body = text.split("---", 2)
    meta = {}
    for line in header.strip().splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return Topic(
        id=meta["id"],
        title=meta["title"],
        summary=meta["summary"],
        order=int(meta.get("order", 99)),
        source=meta.get("source", ""),
        body=body.strip(),
    )


@lru_cache(maxsize=1)
def load_topics(directory: str | None = None) -> dict[str, Topic]:
    folder = Path(directory or settings.content_dir)
    topics = [_parse(p) for p in sorted(folder.glob("*.md")) if p.name.lower() != "readme.md"]
    return {t.id: t for t in sorted(topics, key=lambda t: t.order)}


# ------------------------------------------------------------------------------------------------
# Live examples: short facts computed from the data so the explanations stay concrete and current.
# ------------------------------------------------------------------------------------------------
def _pct(x: float, digits: int = 1) -> str:
    return f"{x * 100:.{digits}f}%"


def _what_is(data: MarketData) -> list[str]:
    xic, xiu = data.funds.loc["XIC.TO"], data.funds.loc["XIU.TO"]
    return [
        f"XIC.TO gives exposure to the whole Canadian stock market for {_pct(xic['expense_ratio'], 2)} a year.",
        f"XIU.TO, the example above, costs {_pct(xiu['expense_ratio'], 2)} a year.",
    ]


def _types(data: MarketData) -> list[str]:
    examples = ["XIC.TO", "ZAG.TO", "VBAL.TO", "VIU.TO", "CGL.TO"]
    return [
        f"{t}: {data.funds.loc[t, 'name']}, volatility {_pct(data.funds.loc[t, 'vol_ann'])} a year."
        for t in examples
        if data.has(t)
    ]


def _fees(data: MarketData) -> list[str]:
    f = data.funds[data.funds["eligible"]]
    cheap, dear = f["expense_ratio"].idxmin(), f["expense_ratio"].idxmax()
    sp500 = f[f["lookalike_group"] == f.loc["VFV.TO", "lookalike_group"]]
    return [
        f"In our list, fees range from {_pct(f.loc[cheap, 'expense_ratio'], 2)} ({cheap}) to "
        f"{_pct(f.loc[dear, 'expense_ratio'], 2)} ({dear}).",
        f"{len(sp500)} funds track almost the same US large-company market, with fees from "
        f"{_pct(sp500['expense_ratio'].min(), 2)} to {_pct(sp500['expense_ratio'].max(), 2)}.",
    ]


def _risk(data: MarketData) -> list[str]:
    med = data.funds[data.funds["eligible"]].groupby("asset_class")["vol_ann"].median().sort_values()
    return ["Typical yearly volatility in our data: " + ", ".join(f"{k} {_pct(v)}" for k, v in med.items()) + "."]


def _hedging(data: MarketData) -> list[str]:
    pairs = [("VFV.TO", "VSP.TO"), ("XEF.TO", "XFH.TO")]
    out = []
    for unhedged, hedged in pairs:
        if data.has(unhedged) and data.has(hedged):
            u, h = data.funds.loc[unhedged, "vol_ann"], data.funds.loc[hedged, "vol_ann"]
            out.append(f"{unhedged} (unhedged) {_pct(u)} vs {hedged} (hedged) {_pct(h)} volatility.")
    return out


def _leveraged(data: MarketData) -> list[str]:
    lev = data.funds[data.funds["is_leveraged"]]
    other = data.funds[~data.funds["is_leveraged"]]["vol_ann"].max()
    return [
        f"{t} ({r['name']}) had {_pct(r['vol_ann'])} volatility, against at most {_pct(other)} for any "
        "other fund in our list."
        for t, r in lev.iterrows()
    ]


def _market(data: MarketData) -> list[str]:
    return [f"Our dataset covers {len(data.funds)} ETFs with monthly returns up to {data.data_as_of}."]


LIVE_EXAMPLES: dict[str, Callable[[MarketData], list[str]]] = {
    "what-is-an-etf": _what_is,
    "types-of-etfs": _types,
    "fees": _fees,
    "risk-and-volatility": _risk,
    "currency-hedging": _hedging,
    "leveraged-etfs": _leveraged,
    "canadian-market": _market,
}


def topic_with_examples(data: MarketData, topic_id: str) -> dict | None:
    topic = load_topics().get(topic_id)
    if topic is None:
        return None
    examples = LIVE_EXAMPLES.get(topic_id, lambda d: [])(data)
    return {**topic.__dict__, "live_examples": examples}
