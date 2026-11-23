"""
Tricky-name tests for the classification rules. Each case lists only the fields it tests.

Run from Part 2 of the notebook, or: python -m src.task2_rule_tests
"""
from src.task2_rules import classify, selection_bucket

# (name, sheet, listing, {field: expected value})
CASES = [
    ("Vanguard S&P 500 Index ETF", "Equity ETF", "CN",
     {"region": "US", "management_style": "Passive", "hedge_policy": "Unhedged (likely)", "leverage_multiple": 1.0,
      "theme_tags": "No specific theme", "derivatives_purpose": "None indicated"}),
    ("iShares Core S&P/TSX Capped Composite Index ETF", "Equity ETF", "CN",          # domestic: hedging not relevant
     {"region": "Canada", "hedge_policy": "Not stated"}),
    ("iShares Gold Bullion ETF", "Commodity ETF", "CN",                               # commodity: no hedge guess
     {"hedge_policy": "Not stated"}),
    ("Vanguard S&P 500 Index ETF CAD-hedged", "Equity ETF", "CN",
     {"hedge_policy": "Hedged", "hedge_target_ccy": "CAD", "derivatives_purpose": "FX hedging"}),
    ("Vanguard FTSE Developed Markets ETF", "Equity ETF", "US",                     # passive with no "Index"
     {"region": "Intl Developed", "management_style": "Passive (likely)"}),
    ("Vanguard Total International Stock ETF", "Equity ETF", "US",                  # includes EM
     {"region": "Global ex-US"}),
    ("Desjardins RI Developed ex-USA ex-Canada - Net-Zero Emissions Pathway ETF", "Equity ETF", "CN",
     {"region": "Intl Developed", "region_detail": "Developed ex-US ex-Canada"}),
    ("iShares Core MSCI All Country World ex Canada Index ETF", "Equity ETF", "CN",
     {"region": "Global ex-Canada"}),
    ("Global X S&P 500 Index Corporate Class ETF", "Equity ETF", "CN",             # brand "Global" ignored
     {"region": "US", "derivatives_indicated": "Needs verification"}),
    ("Fidelity International High Dividend ETF/Canada", "Equity ETF", "CN",        # bare "International"
     {"region": "Unknown"}),
    ("iShares MSCI Canada ETF", "Equity ETF", "US",                                 # real Canada exposure kept
     {"region": "Canada"}),
    ("Global X Nasdaq 100 Covered Call ETF/Canada", "Equity ETF", "CN",            # Nasdaq but not passive
     {"management_style": "Unknown", "derivatives_purpose": "Options income", "region": "US"}),
    ("First Trust Vest U.S. Equity Buffer ETF - February", "Equity ETF", "CN",
     {"derivatives_purpose": "Options (defined outcome)", "region": "US"}),
    ("HAN Nasdaq 100 Daily Covered Call UCITS ETF", "Equity ETF", "US",            # "Daily" is not leverage
     {"leverage_direction": "None indicated", "reset_period": "N.A."}),
    ("YieldMax ULTY Ultra Option Income Strategy ETC", "Equity ETF", "US",         # "Ultra" is not leverage here
     {"leverage_direction": "None indicated"}),
    ("iShares Core Equity ETF Portfolio", "Equity ETF", "CN",
     {"asset_class": "Equity", "asset_subclass": "All-equity portfolio", "rebalancing": "Target weights"}),
    ("ProShares Ultra Gold", "Commodity ETF", "US",                                # futures/swaps, not physical
     {"asset_subclass": "Precious metals (structure unconfirmed)", "leverage_direction": "Long",
      "leverage_multiple": 2.0, "reset_period": "Unknown"}),
    ("DIREXION DAILY GOLD BULL 2X ETF", "Commodity ETF", "US",
     {"leverage_direction": "Long", "leverage_multiple": 2.0, "reset_period": "Daily (name)"}),
    ("iShares Silver Bullion ETF", "Commodity ETF", "CN",                          # "Bullion" is not "Bull"
     {"asset_subclass": "Precious metals (physical)", "leverage_direction": "None indicated",
      "management_style": "Passive (physical metal)", "rebalancing": "N.A. (holds metal)"}),
    ("WisdomTree Physical Gold - GBP Daily Hedged", "Commodity ETF", "US",         # daily hedging, not leverage
     {"hedge_policy": "Hedged", "hedge_target_ccy": "GBP", "leverage_direction": "None indicated"}),
    ("BMO Broad Commodity ETF", "Commodity ETF", "CN",
     {"asset_subclass": "Broad commodity", "derivatives_purpose": "Futures exposure (likely)"}),
    ("Global X High Interest Savings ETF", "BOND ETFs", "CN",
     {"asset_class": "Cash", "term_bucket": "Ultra-short", "region": "N.A. (cash)", "management_style": "N.A. (cash)"}),
    ("JPMorgan Ultra-Short Income ETF", "BOND ETFs", "US",                         # ultra-short bond, not inverse
     {"term_bucket": "Ultra-short", "leverage_direction": "None indicated"}),
    ("PIMCO Enhanced Short Maturity Active Exchange-Traded Fund", "BOND ETFs", "US",
     {"management_style": "Active", "term_bucket": "Short", "leverage_direction": "None indicated"}),
    ("BMO Mid-Term US IG Corporate Bond Hedged to CAD Index ETF", "BOND ETFs", "CN",
     {"bond_sector": "Corporate", "term_bucket": "Mid", "hedge_target_ccy": "CAD", "region": "US"}),
    ("iShares 0-5 Year TIPS Bond Index ETF CAD-Hedged", "BOND ETFs", "CN",
     {"bond_sector": "Inflation-linked", "term_bucket": "Short", "hedge_policy": "Hedged"}),
    ("Example Senior Leveraged Loan ETF", "BOND ETFs", "US",                       # loans are not leverage
     {"bond_sector": "Bank loans", "leverage_direction": "None indicated"}),
    ("PIMCO Monthly Income Fund", "BOND ETFs", "CN",                               # multi-sector: no "Canada (likely)"
     {"region": "Unknown"}),
    ("BMO Equal Weight REITs Index ETF", "Real Estate ETF", "CN",
     {"region": "Canada (likely)", "strategy_tags": "Factor: Equal weight"}),
    ("BMO Dow Jones Industrial Average Hedged to CAD Index ETF", "Equity ETF", "CN",  # index, not a sector
     {"sector_focus": "Diversified", "region": "US"}),
    ("State Street SPDR Portfolio Developed World ex-US ETF", "Equity ETF", "US",  # product line, not allocation
     {"asset_subclass": "Equity", "region": "Intl Developed"}),
    ("Vanguard Real Estate ETF", "Real Estate ETF", "US",
     {"region": "US (likely)"}),
    ("Global X 3-10 Year US Treasury Bond Index ETF", "BOND ETFs", "CN",
     {"region": "US", "bond_sector": "Government", "term_bucket": "Mid"}),
    # floating rate is low duration, not short maturity
    ("Mackenzie Floating Rate Income ETF", "BOND ETFs", "CN",
     {"term_bucket": "Unknown"}),
    ("iShares Floating Rate Bond ETF", "BOND ETFs", "US",
     {"term_bucket": "Unknown"}),
    # bank loans are below-investment-grade credit
    ("Invesco Senior Loan ETF", "BOND ETFs", "US",
     {"bond_sector": "Bank loans", "selection_bucket": "fi_high_yield"}),
]

def run_tests():
    """Returns a list of failures (empty list = all passed)."""
    failures = []
    for name, sheet, listing, expected in CASES:
        got = classify(name, sheet, listing)
        got["selection_bucket"] = selection_bucket(got, sheet)
        for field, want in expected.items():
            if got[field] != want:
                failures.append({"name": name, "field": field, "expected": want, "got": got[field]})
    return failures

if __name__ == "__main__":
    f = run_tests()
    print(f"{len(CASES)} cases, {len(f)} failures")
    for x in f:
        print(x)
