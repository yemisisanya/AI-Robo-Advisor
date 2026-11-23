"""
Task 2 classification rules (name-based), rule version v3.2.

Design notes:
  - "Floating rate" is not treated as short maturity (low duration is not short maturity).
  - Bank loans go to the high-yield (below-investment-grade credit) bucket.
  - refresh_dependents() recomputes derivative and rebalancing labels after manual corrections.
  - other_exposure (default "None indicated") is set only by sourced corrections, e.g. a crypto sleeve.

How it works:
  1. normalize() cleans a fund name so the rules see one consistent format.
  2. Each label has its own small function. Rules only use positive evidence
     from the name; when the name is silent the label is "Unknown" or "Not stated".
  3. classify() runs all functions for one fund and returns a dict of labels.

Labels are preliminary. Spot checks and corrections.csv can override them.
"""
import re

RULE_VERSION = "v3.2-2026-11-09"

# -----------------------------------------------------------------------------
# 1. Normalization
# -----------------------------------------------------------------------------
# Brand names that contain region or strategy words and would fool the rules.

BRAND_NOISE = [
    "GLOBAL X",           # "Global X S&P 500" is a US fund, not a global one
    "CAPITAL GROUP",
    "FIRST TRUST",
    "ROYAL CANADIAN MINT",
]

def normalize(name: str) -> str:
    """Upper case, unify US spellings and hyphens, drop brand noise and the
    trailing 'Canada' that only marks the Canadian-listed version of a fund."""
    s = " " + str(name).upper() + " "
    s = s.replace("U.S.", "US").replace("U. S.", "US")
    s = re.sub(r"[–—]", "-", s)                    # long dashes -> hyphen
    s = s.replace("-", " ")                         # "CAD-HEDGED" -> "CAD HEDGED", "EX-USA" -> "EX USA"
    s = re.sub(r"[^A-Z0-9&%+/\. ]", " ", s)        # drop other punctuation
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r" USA ", " US ", s)
    # "... ETF/Canada", "... Fund Canada", "... ETFs Canada Etf" at the end = listing marker, not exposure

    # The word before must be ETF/FUND/SELECT or a slash, so "iShares MSCI Canada ETF" (real Canada exposure) is kept.

    s = re.sub(r"(ETFS|ETF|FUND|SELECT)\s*/?\s*CANADA( ETF)?\s*$", r"\1 ", s.rstrip())
    for b in BRAND_NOISE:
        s = s.replace(" " + b + " ", " ")

    s = s.replace(" SPDR PORTFOLIO ", " SPDR ")
    return " " + re.sub(r"\s+", " ", s).strip() + " "

def has(s: str, *phrases) -> bool:
    """Whole-word / whole-phrase match on a normalized name."""
    for p in phrases:
        if re.search(r"(?<![A-Z0-9])" + re.escape(p) + r"(?![A-Z0-9])", s):
            return True
    return False

# -----------------------------------------------------------------------------
# 2. Issuer
# -----------------------------------------------------------------------------
ISSUERS = [  # brand phrase at the START of the upper-case name -> issuer
    ("VANGUARD", "Vanguard"), ("ISHARES", "iShares (BlackRock)"), ("BLACKROCK", "iShares (BlackRock)"),
    ("BMO", "BMO"), ("GLOBAL X", "Global X"), ("BETAPRO", "Global X"), ("HORIZONS", "Global X"),
    ("TD ", "TD"), ("RBC", "RBC"), ("CIBC", "CIBC"), ("SCOTIA", "Scotia"), ("NBI", "National Bank"),
    ("DESJARDINS", "Desjardins"), ("FIDELITY", "Fidelity"), ("MACKENZIE", "Mackenzie"), ("CI ", "CI"),
    ("INVESCO", "Invesco"), ("FRANKLIN", "Franklin Templeton"), ("DYNAMIC", "Dynamic"), ("PURPOSE", "Purpose"),
    ("HAMILTON", "Hamilton"), ("HARVEST", "Harvest"), ("CAPITAL GROUP", "Capital Group"), ("PIMCO", "PIMCO"),
    ("JPMORGAN", "JPMorgan"), ("J.P. MORGAN", "JPMorgan"), ("JP MORGAN", "JPMorgan"), ("SPDR", "State Street"),
    ("STATE STREET", "State Street"), ("SS SPDR", "State Street"), ("SCHWAB", "Schwab"), ("DIREXION", "Direxion"),
    ("PROSHARES", "ProShares"), ("MANULIFE", "Manulife"), ("FIRST TRUST", "First Trust"), ("FT ", "First Trust"),
    ("WISDOMTREE", "WisdomTree"), ("DIMENSIONAL", "Dimensional"), ("AVANTIS", "Avantis"), ("EVOLVE", "Evolve"),
    ("NINEPOINT", "Ninepoint"), ("MIDDLEFIELD", "Middlefield"), ("BROMPTON", "Brompton"), ("AGF", "AGF"),
    ("IA CLARINGTON", "iA Clarington"), ("GUARDIAN", "Guardian"), ("ROYAL CANADIAN MINT", "Royal Canadian Mint"),
    ("XTRACKERS", "Xtrackers"), ("AMUNDI", "Amundi"), ("NUVEEN", "Nuveen"), ("PGIM", "PGIM"),
    ("T ROWE", "T. Rowe Price"), ("T. ROWE", "T. Rowe Price"), ("GRANITESHARES", "GraniteShares"),
    ("SPROTT", "Sprott"), ("VANECK", "VanEck"), ("INNOVATOR", "Innovator"), ("PACER", "Pacer"),
    ("GOLDMAN SACHS", "Goldman Sachs"), ("MATTHEWS", "Matthews"), ("NORTHERN TRUST", "Northern Trust"),
    ("FLEXSHARES", "Northern Trust"), ("CORGI", "Corgi"), ("ABRDN", "abrdn"), ("RUSSELL INVESTMENTS", "Russell Investments"),
    ("VICTORYSHARES", "Victory Capital"), ("KRANESHARES", "KraneShares"), ("HARBOR", "Harbor"),
    ("COLUMBIA", "Columbia Threadneedle"), ("NEUBERGER", "Neuberger Berman"), ("CAMBRIA", "Cambria"),
    ("JOHN HANCOCK", "John Hancock"), ("BNY", "BNY"), ("NYLI", "New York Life"), ("SIMPLIFY", "Simplify"),
    ("ALPS", "ALPS"), ("MFS", "MFS"), ("ALLIANZIM", "AllianzIM"), ("WEALTHSIMPLE", "Wealthsimple"),
    ("LYSANDER", "Lysander-Canso"), ("AB ", "AllianceBernstein"), ("BAILLIE GIFFORD", "Baillie Gifford"),
    ("JANUS", "Janus Henderson"), ("VOYA", "Voya"), ("POLEN", "Polen"), ("KURV", "Kurv"), ("PRINCIPAL", "Principal"),
    ("THORNBURG", "Thornburg"), ("NEOS", "NEOS"), ("HARTFORD", "Hartford"), ("VIRTUS", "Virtus"),
    ("AMERICAN CENTURY", "American Century"), ("TCW", "TCW"), ("YIELDMAX", "YieldMax"), ("CORTON", "Corton"),
    ("HUMILIS", "Humilis"), ("ACCELERATE", "Accelerate"), ("BROOKFIELD", "Brookfield"), ("ROCKLINC", "Rocklinc"),
]

def issuer(name: str) -> str:
    """Match brand words at the START of the name only, so index names such as
    'Russell 2000' inside a name are not mistaken for an issuer."""
    up = str(name).upper().strip() + " "
    for phrase, iss in ISSUERS:
        if up.startswith(phrase):
            return iss
    return "Unknown"

# -----------------------------------------------------------------------------
# 3. Region
# -----------------------------------------------------------------------------
EM_COUNTRIES = ("CHINA", "CHINESE", "INDIA", "KOREA", "KOSPI", "BRAZIL", "TAIWAN", "MEXICO",
                "INDONESIA", "SAUDI", "LATIN AMERICA", "FRONTIER")
DM_WORDS = ("EAFE", "EUROPE", "EUROPEAN", "EURO", "EUROZONE", "JAPAN", "JAPANESE", "UK", "UNITED KINGDOM",
            "GERMANY", "GERMAN", "SWITZERLAND", "SWISS", "AUSTRALIA", "AUSTRALIAN", "FRANCE", "IRELAND",
            "NORWAY", "DENMARK", "NETHERLANDS", "BELGIUM", "SPAIN", "ITALY", "SWEDEN", "FINLAND", "AUSTRIA",
            "SINGAPORE", "HONG KONG", "ISRAEL", "NEW ZEALAND")
US_WORDS = ("US", "S&P 500", "S&P500", "NASDAQ", "RUSSELL", "DOW JONES", "AMERICA", "AMERICAN",
            "TREASURY", "TIPS", "SPACEX")  # TIPS/Treasury are US unless another region appears

def region(n: str, sheet: str, listing: str):
    """Most specific phrases first."""
    if sheet == "Commodity ETF":
        return "N.A. (commodity)", "Commodity exposure"
    if has(n, "PORTFOLIO", "ALL IN ONE", "ASSET ALLOCATION") and not has(n, "COVERED CALL"):
        return "Multi-region", "Asset allocation portfolio"
    ex_us = has(n, "EX US", "EX USA", "EX U S")
    ex_ca = has(n, "EX CANADA")
    if ex_us and ex_ca:
        if has(n, "DEVELOPED"):
            return "Intl Developed", "Developed ex-US ex-Canada"
        return "Global ex-US", "Global ex-US ex-Canada"
    if ex_ca:
        return "Global ex-Canada", "Global ex-Canada"
    if has(n, "EX NORTH AMERICA"):
        return "Intl Developed", "Developed ex North America"
    if ex_us or has(n, "TOTAL INTERNATIONAL"):
        if has(n, "DEVELOPED"):
            return "Intl Developed", "Developed ex-US"
        return "Global ex-US", "Global ex-US (may include EM)"
    if has(n, "EMERGING", "EM", *EM_COUNTRIES):
        return "Emerging", "Emerging markets"
    if has(n, "DEVELOPED", *DM_WORDS):
        return "Intl Developed", "Developed markets"
    if has(n, "ALL COUNTRY", "ACWI", "AC WORLD", "WORLD", "GLOBAL"):
        return "Global", "Global"
    if has(n, "NORTH AMERICA", "NORTH AMERICAN"):
        return "North America", "US + Canada"
    if has(n, "CANADA", "CANADIAN", "TSX", "S&P/TSX"):
        return "Canada", "Canada"
    if has(n, *US_WORDS):
        return "US", "United States"
    if has(n, "ASIA", "ASIA PACIFIC", "PACIFIC", "ASIAN"):
        return "Unknown", "Asia / Pacific (mix of developed and emerging)"
    if has(n, "INTERNATIONAL"):
        return "Unknown", "International (developed or incl. EM unclear)"
    # Canadian-listed bond and REIT funds with no region words are usually domestic: label as "likely".

    if listing == "CN" and sheet in ("BOND ETFs", "Real Estate ETF"):
        return "Canada (likely)", "No region word; Canadian listing"
    if listing == "US" and sheet in ("BOND ETFs", "Real Estate ETF"):
        return "US (likely)", "No region word; US listing"
    return "Unknown", "No region word"

# -----------------------------------------------------------------------------
# 4. Asset class, bond sector, term
# -----------------------------------------------------------------------------
def asset_class(n: str, sheet: str):
    """Returns (asset_class, asset_subclass)."""
    if sheet == "Real Estate ETF":
        return "Real Estate", "Listed real estate / REITs"
    if sheet == "Commodity ETF":
        if has(n, "PHYSICAL", "BULLION"):
            return "Commodity", "Precious metals (physical)"
        if has(n, "GOLD", "SILVER", "PLATINUM", "PALLADIUM", "PRECIOUS"):
            return "Commodity", "Precious metals (structure unconfirmed)"
        if has(n, "OIL", "CRUDE", "NATURAL GAS", "GAS", "WHEAT", "CORN", "AGRICULTURE", "AGRICULTURAL",
               "COPPER", "URANIUM", "CARBON"):
            return "Commodity", "Single commodity"
        if has(n, "BROAD", "COMMODITY", "COMMODITIES", "DIVERSIFIED"):
            return "Commodity", "Broad commodity"
        return "Commodity", "Unknown"
    if sheet == "BOND ETFs":
        if has(n, "CASH", "SAVINGS", "MONEY MARKET", "HIGH INTEREST", "T BILL", "T BILLS", "TREASURY BILL"):
            return "Cash", "Cash / money market"
        return "Fixed Income", bond_sector(n)
    # Equity sheet
    if has(n, "PORTFOLIO", "ALL IN ONE", "ASSET ALLOCATION") and not has(n, "COVERED CALL"):
        if has(n, "EQUITY", "ALL EQUITY"):
            return "Equity", "All-equity portfolio"
        return "Multi-Asset", "Balanced portfolio"
    return "Equity", "Equity"

def bond_sector(n: str) -> str:
    """Bond type, independent of maturity."""
    if has(n, "LOAN", "LOANS"):
        return "Bank loans"
    if has(n, "TIPS", "REAL RETURN", "INFLATION"):
        return "Inflation-linked"
    if has(n, "EMERGING", "EM"):
        return "EM debt"
    if has(n, "HIGH YIELD", "HY"):
        return "High yield"
    if has(n, "PREFERRED"):
        return "Preferred"
    if has(n, "CLO"):
        return "CLO"
    if has(n, "CORPORATE", "CORP", "CREDIT", "INVESTMENT GRADE", "IG"):
        return "Corporate"
    if has(n, "GOVERNMENT", "GOVT", "TREASURY", "SOVEREIGN", "FEDERAL", "PROVINCIAL"):
        return "Government"
    if has(n, "AGGREGATE", "CORE", "UNIVERSE", "TOTAL BOND", "BROAD"):
        return "Core / aggregate"
    if has(n, "UNCONSTRAINED", "MULTI SECTOR", "FLEXIBLE", "STRATEGIC", "INCOME", "TOTAL RETURN", "OPPORTUNITIES"):
        return "Multi-sector"
    return "Unknown"

def term_bucket(n: str, sheet: str, asset_cls: str) -> str:
    """Maturity bucket for bonds and cash."""
    if sheet != "BOND ETFs":
        return "N.A."
    # "Floating rate" is NOT used here: floating coupons give low rate duration, not short maturity.

    if asset_cls == "Cash" or has(n, "ULTRA SHORT", "ULTRASHORT", "0 1 YEAR", "0 3 MONTH"):
        return "Ultra-short"
    if has(n, "SHORT", "SHORT TERM", "SHORT DURATION", "SHORT MATURITY", "LOW DURATION",
           "0 5 YEAR", "1 5 YEAR", "1 3 YEAR", "0 3 YEAR"):
        return "Short"
    if has(n, "INTERMEDIATE", "MID TERM", "MID", "3 10 YEAR", "5 10 YEAR", "3 7 YEAR", "7 10 YEAR"):
        return "Mid"
    if has(n, "LONG", "LONG TERM", "10+ YEAR", "20+ YEAR", "25+ YEAR", "20 YEAR", "30 YEAR"):
        return "Long"
    return "Unknown"

# -----------------------------------------------------------------------------
# 5. Leverage
# -----------------------------------------------------------------------------
def leverage(n: str, sheet: str):
    """Returns (leverage_direction, leverage_multiple, reset_period).
    multiple is a number, or None when leverage is indicated but the size is not."""
    proshares_like = has(n, "PROSHARES", "DIREXION", "BETAPRO", "DAILY", "GRANITESHARES")
    loan = has(n, "LEVERAGED LOAN", "LEVERAGED LOANS")
    m = re.search(r"(?<![A-Z0-9\.])(\d+(?:\.\d+)?)X(?![A-Z0-9])", n)
    multiple = float(m.group(1)) if m else None
    if has(n, "ULTRAPRO"):
        multiple = multiple or 3.0
    elif has(n, "ULTRASHORT") and has(n, "PROSHARES"):
        multiple = multiple or 2.0
    elif has(n, "ULTRA") and has(n, "PROSHARES"):
        multiple = multiple or 2.0

    inverse = has(n, "INVERSE", "BEAR") or (has(n, "ULTRASHORT") and has(n, "PROSHARES")) \
        or (sheet != "BOND ETFs" and has(n, "SHORT") and proshares_like)
    long_lev = (multiple is not None and multiple > 1) or has(n, "BULL") \
        or (has(n, "LEVERAGED") and not loan)

    if not (inverse or long_lev):
        return "None indicated", 1.0, "N.A."
    direction = "Inverse" if inverse else "Long"
    # An inverse fund with no number in its name keeps multiple = None (size unknown).

    if direction == "Inverse" and multiple is not None:
        multiple = -abs(multiple)
    reset = "Daily (name)" if has(n, "DAILY") else "Unknown"
    return direction, multiple, reset

# -----------------------------------------------------------------------------
# 6. Currency hedging
# -----------------------------------------------------------------------------
def hedge(n: str):
    """Returns (hedge_policy, hedge_target_ccy)."""
    if not has(n, "HEDGED", "HEDGED TO CAD", "CAD HEDGED"):
        return "Not stated", "N.A."
    for code, words in [("CAD", ("CAD", "CANADIAN DOLLAR")), ("USD", ("USD",)), ("EUR", ("EUR",)),
                        ("GBP", ("GBP",)), ("CHF", ("CHF",))]:
        if has(n, *words):
            return "Hedged", code
    return "Hedged", "Unknown"

# -----------------------------------------------------------------------------
# 7. Management style and strategy
# -----------------------------------------------------------------------------
PROVIDERS = ("FTSE", "MSCI", "S&P", "S&P 500", "S&P/TSX", "RUSSELL", "SOLACTIVE", "BLOOMBERG", "NASDAQ",
             "MORNINGSTAR", "STOXX", "CRSP", "DOW JONES", "ICE", "MARKIT", "KOSPI")
NOT_PASSIVE_HINTS = ("PREMIUM", "INCOME", "COVERED CALL", "ENHANCED", "BUFFER", "YIELD MAXIMIZER",
                     "BUYWRITE", "BUY WRITE", "OPTION", "OPTIONS", "UNCONSTRAINED", "TARGET", "STRATEGY")

def management_style(n: str) -> str:
    if has(n, "ACTIVE", "ACTIVELY"):
        return "Active"
    if has(n, "INDEX", "INDEXED", "TRACKER"):
        return "Passive"
    if has(n, *NOT_PASSIVE_HINTS):
        return "Unknown"
    if has(n, *PROVIDERS):
        return "Passive (likely)"
    return "Unknown"

def strategy_tags(n: str, sheet: str, subclass: str) -> list:
    tags = []
    if has(n, "COVERED CALL", "PREMIUM YIELD", "YIELD MAXIMIZER", "ENHANCED YIELD", "BUYWRITE", "BUY WRITE",
           "OPTION INCOME", "PREMIUM INCOME", "EQUITY PREMIUM"):
        tags.append("Covered call / options income")
    if has(n, "BUFFER", "TAIL HEDGE", "DEFINED OUTCOME", "STRUCTURED"):
        tags.append("Defined outcome")
    factors = [f for f, words in [
        ("Value", ("VALUE",)), ("Growth", ("GROWTH",)), ("Momentum", ("MOMENTUM",)),
        ("Quality", ("QUALITY",)), ("Low volatility", ("LOW VOLATILITY", "LOW VOL", "MIN VOL", "MINIMUM VOLATILITY", "DEFENSIVE")),
        ("Multifactor", ("MULTIFACTOR", "MULTI FACTOR", "FACTOR")), ("Equal weight", ("EQUAL WEIGHT",)),
    ] if has(n, *words)]
    if "PORTFOLIO" in n and "Growth" in factors:      # "Growth ETF Portfolio" is a risk level, not a factor
        factors.remove("Growth")
    tags += [f"Factor: {f}" for f in factors]
    if sheet != "BOND ETFs" and has(n, "DIVIDEND", "DIVIDENDS", "ARISTOCRATS", "CASH FLOW KINGS"):
        tags.append("Dividend")
    if has(n, "ESG", "SUSTAINABLE", "SUSTAINABILITY", "SRI", "CLIMATE", "NET ZERO", "PARIS", "FOSSIL",
           "LOW CARBON", "RESPONSIBLE", "RI"):
        tags.append("ESG")
    if subclass in ("All-equity portfolio", "Balanced portfolio"):
        tags.append("Asset allocation")
    return tags

SECTORS = [
    ("Financials", ("BANK", "BANKS", "FINANCIAL", "FINANCIALS", "INSURANCE")),
    ("Energy", ("ENERGY", "OIL & GAS", "OIL", "PIPELINE", "PIPELINES")),
    ("Technology", ("TECHNOLOGY", "TECH", "SEMICONDUCTOR", "SEMICONDUCTORS", "SOFTWARE")),
    ("Health Care", ("HEALTH CARE", "HEALTHCARE", "BIOTECH", "BIOTECHNOLOGY", "PHARMA", "PHARMACEUTICAL")),
    ("Utilities", ("UTILITIES", "UTILITY")),
    ("Infrastructure", ("INFRASTRUCTURE",)),
    ("Materials", ("MATERIALS", "MINING", "MINERS", "METALS")),
    ("Industrials", ("INDUSTRIALS", "INDUSTRIAL")),
    ("Consumer", ("CONSUMER", "STAPLES", "DISCRETIONARY")),
    ("Communication", ("TELECOM", "COMMUNICATION", "COMMUNICATIONS", "MEDIA")),
]
THEMES = [
    ("AI & robotics", ("ARTIFICIAL INTELLIGENCE", "AI", "ROBOTICS", "AUTOMATION")),
    ("Clean energy / transition", ("CLEAN ENERGY", "RENEWABLE", "SOLAR", "HYDROGEN", "BATTERY", "LITHIUM", "URANIUM")),
    ("Cybersecurity", ("CYBER", "CYBERSECURITY")),
    ("Crypto", ("BITCOIN", "ETHER", "ETHEREUM", "CRYPTO", "BLOCKCHAIN")),
    ("Innovation", ("INNOVATION", "DISRUPTIVE", "NEXT GEN", "FUTURE")),
    ("Defense & space", ("DEFENSE", "DEFENCE", "AEROSPACE", "SPACE", "SPACEX")),
]

def sector_focus(n: str, sheet: str) -> str:
    if sheet != "Equity ETF":
        return "N.A."
    n = n.replace(" INDUSTRIAL AVERAGE ", " ")   # Dow Jones Industrial Average is a broad index, not a sector
    for sec, words in SECTORS:
        if has(n, *words):
            return sec
    return "Diversified"

def theme_tags(n: str) -> list:
    return [t for t, words in THEMES if has(n, *words)]

# -----------------------------------------------------------------------------
# 8. Derivatives and rebalancing
# -----------------------------------------------------------------------------
def derivatives(n, sheet, subclass, hedge_policy, strat, lev_dir):
    """Returns (derivatives_indicated, derivatives_purpose list)."""
    purposes = []
    if hedge_policy == "Hedged":
        purposes.append("FX hedging")
    if "Covered call / options income" in strat:
        purposes.append("Options income")
    if "Defined outcome" in strat:
        purposes.append("Options (defined outcome)")
    if sheet == "Commodity ETF" and subclass in ("Single commodity", "Broad commodity"):
        purposes.append("Futures exposure (likely)")
    if has(n, "SWAP"):
        purposes.append("Swap exposure")
    if lev_dir != "None indicated":
        purposes.append("Leveraged or inverse exposure")
    if purposes:
        return "Yes (name)", purposes
    if has(n, "CORPORATE CLASS"):          # some Global X corporate class ETFs use swaps; not all
        return "Needs verification", []
    return "Not indicated", []

def rebalancing(style, strat, lev_dir, reset, asset_cls):
    if lev_dir != "None indicated":
        # keeps the evidence source: "Daily (name)" -> "Daily reset (name)", "Daily (issuer)" -> "Daily reset (issuer)"

        return "Daily reset " + reset[len("Daily "):] if reset.startswith("Daily") else "Unknown"
    if "Asset allocation" in strat:
        return "Target weights"
    if style == "Passive (physical metal)":
        return "N.A. (holds metal)"
    if style == "N.A. (cash)":
        return "N.A. (cash)"
    if style in ("Passive", "Passive (likely)"):
        return "Tracks index rules (frequency unknown)"
    if style == "Active":
        return "Manager discretion"
    return "Unknown"

# -----------------------------------------------------------------------------
# 9. Run everything for one fund
# -----------------------------------------------------------------------------
def classify(name: str, sheet: str, listing: str) -> dict:
    n = normalize(name)
    ac, sub = asset_class(n, sheet)
    reg, reg_detail = region(n, sheet, listing)
    lev_dir, lev_mult, reset = leverage(n, sheet)
    hp, ht = hedge(n)
    # Canadian-listed equity/bond/REIT funds with foreign exposure and no "hedged" in the name are usually
    # unhedged (e.g. VFV vs VSP). Labelled "likely" because some funds hedge without saying so in the name.

    if hp == "Not stated" and listing == "CN" and sheet != "Commodity ETF" and ac != "Cash" and reg in (
            "US", "Intl Developed", "Emerging", "Global", "Global ex-US", "Global ex-Canada", "North America"):
        hp = "Unhedged (likely)"
    style = management_style(n)
    if sub == "Precious metals (physical)" and style == "Unknown":
        style = "Passive (physical metal)"           # holds bullion; no stock picking
    if ac == "Cash":
        style = "N.A. (cash)"
    strat = strategy_tags(n, sheet, sub)
    if lev_dir == "Long":
        strat.append("Leveraged")
    elif lev_dir == "Inverse":
        strat.append("Inverse")
    sec = sector_focus(n, sheet)
    themes = theme_tags(n)
    d_ind, d_purp = derivatives(n, sheet, sub, hp, strat, lev_dir)
    # "Canada (likely)" is only kept for bond types that are usually domestic; others go back to Unknown.

    if ac == "Cash":
        reg, reg_detail = "N.A. (cash)", "Cash / money market"
    if reg == "Canada (likely)" and sheet == "BOND ETFs" and sub in (
            "Multi-sector", "Unknown", "High yield", "EM debt", "Bank loans", "CLO"):
        reg, reg_detail = "Unknown", "No region word"
    if not strat:
        strat = ["Broad index"] if style in ("Passive", "Passive (likely)") and sec in ("Diversified", "N.A.") and not themes \
            else ["Not stated"]
    return {
        "name_normalized": n.strip(),
        "issuer": issuer(name),
        "asset_class": ac,
        "asset_subclass": sub,
        "bond_sector": sub if ac == "Fixed Income" else ("Cash" if ac == "Cash" else "N.A."),
        "term_bucket": term_bucket(n, sheet, ac),
        "region": reg,
        "region_detail": reg_detail,
        "sector_focus": sec,
        "theme_tags": "|".join(themes) if themes else "No specific theme",   # not "None": pandas reads "None" as missing
        "management_style": style,
        "strategy_tags": "|".join(strat),
        "hedge_policy": hp,
        "hedge_target_ccy": ht,
        "derivatives_indicated": d_ind,
        "derivatives_purpose": "|".join(d_purp) if d_purp else "None indicated",
        "leverage_direction": lev_dir,
        "leverage_multiple": lev_mult,
        "reset_period": reset,
        "rebalancing": rebalancing(style, strat, lev_dir, reset, ac),
        "other_exposure": "None indicated",   # set only by checked corrections
        "rule_version": RULE_VERSION,
    }


# Fields computed from other labels. After a correction changes a base field, these are recomputed.

DEPENDENT_FIELDS = ("derivatives_indicated", "derivatives_purpose", "rebalancing")
BASE_FIELDS_FOR_DEPENDENTS = ("hedge_policy", "management_style", "strategy_tags", "leverage_direction",
                              "reset_period", "asset_subclass", "asset_class")

def refresh_dependents(lab: dict, sheet: str, checked: bool) -> dict:
    """Recompute derivatives and rebalancing from the (possibly corrected) base labels.
    If checked=True, a derivative signal that came from a checked field is labelled 'Yes (checked)'."""
    strat = lab["strategy_tags"].split("|")
    d_ind, d_purp = derivatives(" " + lab["name_normalized"] + " ", sheet, lab["asset_subclass"],
                                lab["hedge_policy"], strat, lab["leverage_direction"])
    if checked and d_ind == "Yes (name)":
        d_ind = "Yes (checked)"
    return {
        "derivatives_indicated": d_ind,
        "derivatives_purpose": "|".join(d_purp) if d_purp else "None indicated",
        "rebalancing": rebalancing(lab["management_style"], strat, lab["leverage_direction"],
                                   lab["reset_period"], lab["asset_class"]),
    }

# -----------------------------------------------------------------------------
# 10. Selection bucket (one per fund)
# -----------------------------------------------------------------------------
def selection_bucket(lab: dict, sheet: str):
    """Assign exactly one quota bucket, or None if the fund fits no bucket."""
    strat = lab["strategy_tags"].split("|")
    if lab["leverage_direction"] != "None indicated":
        return "commodity_leveraged" if sheet == "Commodity ETF" else None
    if sheet == "Real Estate ETF":
        return "real_estate_canada" if lab["region"].startswith("Canada") else "real_estate_global_us"
    if sheet == "Commodity ETF":
        if lab["asset_subclass"] == "Precious metals (physical)":
            return "commodity_precious_physical"
        if lab["asset_subclass"] == "Broad commodity":
            return "commodity_broad_futures"
        return None
    if sheet == "BOND ETFs":
        sec, term, reg = lab["bond_sector"], lab["term_bucket"], lab["region"]
        if lab["asset_class"] == "Cash" or term == "Ultra-short":
            return "fi_cash_ultrashort"
        if sec in ("High yield", "Bank loans"):      # below-investment-grade credit
            return "fi_high_yield"
        if sec == "EM debt":
            return "fi_global_em"
        if sec in ("Government", "Inflation-linked"):
            return "fi_government_inflation"
        if sec == "Corporate":
            return "fi_corporate"
        if term == "Short":
            return "fi_short"
        if sec == "Core / aggregate":
            return "fi_global_em" if reg in ("Global", "Global ex-US", "Global ex-Canada", "Intl Developed") else "fi_core_aggregate"
        if reg in ("Global", "Global ex-US", "Global ex-Canada", "Intl Developed"):
            return "fi_global_em"
        return None
    # Equity sheet
    if "Asset allocation" in strat:
        return "asset_allocation"
    if "Covered call / options income" in strat:
        return "equity_covered_call"
    if "Defined outcome" in strat:
        return None
    if lab["sector_focus"] not in ("Diversified", "N.A.") or lab["theme_tags"] != "No specific theme":
        return "equity_sector_theme"
    if any(t.startswith("Factor") or t == "Dividend" for t in strat):
        return "equity_factor_dividend"
    return {"US": "equity_us", "Intl Developed": "equity_intl_developed", "Emerging": "equity_emerging",
            "Global": "equity_global", "Global ex-US": "equity_global", "Global ex-Canada": "equity_global"
            }.get(lab["region"])

# Index phrases used to cap duplicates of the same exposure
EXPOSURE_PHRASES = ("S&P 500", "NASDAQ 100", "NASDAQ", "EAFE", "ACWI", "ALL COUNTRY", "RUSSELL 2000",
                    "RUSSELL 1000", "TOTAL MARKET", "DOW JONES", "S&P/TSX 60", "S&P/TSX")

def exposure_key(lab: dict, bucket: str):
    """Funds sharing this key track the same exposure; None means no cap applies.
    Hedge policy is part of the key, so a hedged/unhedged pair counts separately."""
    n = " " + lab["name_normalized"] + " "
    for p in EXPOSURE_PHRASES:
        if has(n, p):
            return f"{bucket}|{p}|{lab['hedge_policy']}"
    return None
