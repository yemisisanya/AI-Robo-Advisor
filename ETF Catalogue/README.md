# Task 2: ETF Dataset and Classification

**MMA 823 Team 11 · AI Robo-Advisor Kit**

This folder builds the ETF data that the rest of the project uses: a catalogue of **100 Canadian- and US-listed ETFs**, labelled by asset class, theme, industry, currency, volatility, leverage, strategy, rebalancing and cost, with **5 years of monthly returns in Canadian dollars** and look-through sector weights. One notebook, `etf_catalogue.ipynb`, produces every number, and it reruns offline from saved files.

## At a glance

| Item | Value |
|---|---|
| Funds | 100 (78 Canadian-listed, 22 US-listed) in 23 buckets |
| Asset classes | Equity 59, Fixed income 25, Real estate 6, Commodity 6, Multi-asset 2, Cash 2 |
| Return window | 60 monthly returns in CAD, November 2021 to October 2026 |
| Volatility bands | Low < 8% (29 funds), Medium 8% to 15% (41), High > 15% (30) |
| Sector weights | 67 stock-holding funds |
| Main outputs (`data/processed/`) | `catalogue.csv`, `returns_wide.csv`, `sector_weights_long.csv`, `data_dictionary.md`, `qa_summary.md` |

## Data sources

| Source | Used for | Date |
|---|---|---|
| Instructor file `ETF_List_Data.xlsx` (4 sheets) | Fund list, names, AUM (USD), expense ratio | As-of date not stated in the file |
| Issuer websites | 8 Canadian core funds missing from the file; corrections | Checked November 9 to 11, 2026 |
| Yahoo Finance (`yfinance`) | Daily adjusted close; sector weights and stock share | Prices to October 31, 2026; sectors downloaded November 11, 2026 |
| Bank of Canada Valet API (FXUSDCAD) | USD to CAD conversion | Downloaded November 8, 2026 |

Every download is saved in `data/raw/` with its date, so a rerun gives the same results.

## How we built it

### Step 1. Clean the instructor file

**What we did:** Read all 4 sheets, removed summary and blank rows (3,430 rows → 3,110 products), turned text such as "0.20%" into numbers, and gave each fund a permanent `fund_id`. Every row keeps its sheet name and Excel row number.

**Why:** Any number in the catalogue can be traced back to the source cell. A permanent ID means a rerun never reshuffles funds, so the other tasks can join on it safely.

### Step 2. Label every fund

**What we did:** Labelled 1,671 funds (1,663 Canadian- or US-listed funds from the file, plus 8 Canadian core funds from issuer websites) with documented rules applied to fund names (`src/task2_rules.py`). Then we applied 25 field-level corrections from issuer documents (`data/manual/corrections.csv`).

**Why:**
- **Name rules:** Yahoo has no category data for Canadian ETFs, and the instructor file has no labels for most of the fields the brief asks for. Name rules are transparent and give the same answer every time. They are tested on 36 known traps (for example, "Bullion" is not "Bull", and "Global X S&P 500" is a US equity fund).
- **Honest labels:** when a name gives no evidence, the label says "Unknown", "Not stated" or "likely" instead of guessing. "Not indicated" never means "No".
- **Guarded corrections:** each correction needs a source link and must match the fund ID, ticker and current value, or the notebook stops. A later rule change cannot make a fix overwrite the wrong value.
- **8 supplements:** the file has almost no domestic Canadian equity or bond index funds (such as XIC, ZAG and VBAL), which a Canadian investor would expect to see first.

### Step 3. Select 100 funds

| Stage | Funds |
|---|---|
| Rows in the instructor workbook | 3,430 |
| Products after cleaning | 3,110 |
| Canadian- or US-listed, plus 8 supplements | 1,671 |
| Eligible: ETF (not ETN/ETC), expense ratio available, AUM ≥ US$50M, fits a bucket | 837 |
| Considered, walking down each bucket's ranked list | 120 |
| **Selected** (20 skipped: 15 short history, 5 exposure cap) | **100** |

**Selection rules** (all in `config.yaml`):
1. **23 buckets with fixed quotas**, for example US equity 12, international developed 9, short-term bonds 4, physical gold 3.
2. Inside each bucket, **largest AUM first**, with Canadian listings preferred.
3. **One slot per bucket for the largest US-listed fund.**
4. **At most 2 funds per exposure** (for example, two S&P 500 funds). Hedged and unhedged versions count separately.
5. **At least 36 monthly returns** in the window.
6. Slots a bucket cannot fill move to a related bucket.

**Why:**
- **Quotas** make the menu cover what a DIY investor needs (core equity, bonds, cash, real assets, themes, income), so the largest category cannot crowd out the rest.
- **AUM** is a simple, objective proxy for liquidity and for the risk that a fund closes. Canadian listings come first because the client is Canadian and invests in CAD.
- **The US slot and the hedged/unhedged pairs** let us show the currency effect, a key teaching point for the panel.
- **The exposure cap** stops the list from filling up with near-identical funds.
- **36 months** (3 years) is a common minimum for a stable volatility estimate.
- **Leveraged funds** (only AGQ, 2× silver) stay in the catalogue because the brief asks about leverage, but they are marked `optimizer_eligible = No`: a daily reset makes long-term returns depend on the path of prices.

### Step 4. Returns and volatility

**What we did:**
- Monthly total returns from Yahoo **adjusted close** (distributions reinvested, fees already deducted), using 61 month-ends from October 2021 to October 2026.
- **Everything in CAD.** USD-priced funds are converted at the Bank of Canada rate on the fund's last trading day of each month: (1 + r_CAD) = (1 + r_USD) × FX_t / FX_t-1.
- A month-end price is **withheld if the last trade is more than 7 days old**. Missing months stay blank; they are never filled.
- **Volatility** = sample standard deviation of monthly returns × √12, over each fund's own window (36 to 60 returns).

**Why:**
- **CAD**, because the client is a Canadian investor. A USD return alone would hide the currency risk the client actually bears.
- **Monthly, not daily:** monthly returns are less noisy, match a long-term investor's horizon, and are the usual basis for portfolio risk estimates.
- **Stale-price rule and blanks:** an old or filled-in price creates a fake, smooth return and understates risk. Only one month-end was withheld (FEQT, April 2024).
- **Each fund's own window** keeps 11 younger but useful funds in the set. The trade-off is that windows differ, so the window and the number of returns are stored next to every volatility.

### Step 5. Sector look-through

**What we did:** For the 67 stock-holding funds, we took sector weights from Yahoo Finance (Morningstar sectors) and scaled them by each fund's stock share, so each weight is a share of the whole fund. One fund that Yahoo does not cover (ZGEQ) uses the issuer's GICS breakdown, mapped to the same names.

**Why:**
- The label `sector_focus` says "Diversified" for broad funds, but a user may want "more technology" or "no oil and gas". The weights answer that.
- **Share of the whole fund**, so balanced funds are not overstated: VBAL is about 62% stocks, so its sector weights add up to 0.62, not 1.
- **We kept Yahoo's Morningstar sector names** instead of forcing a GICS mapping. They are close to GICS but not identical.
- **Precision is about ±2 points:** funds that track the same index differ by at most 1.8 points in any sector.

### Step 6. Quality checks

| Check | Result |
|---|---|
| Rule tests on tricky names | 36 of 36 pass |
| Automated checks in every part (row counts, unique IDs, no missing FX, return counts) | All pass |
| Manual check of 20 funds against issuer documents | Currency, leverage, asset type and region 100% correct; management style 85%; expense ratio 80% (errors fixed through corrections) |
| Twin funds (same index, different issuer) | Volatility within 0.1 points (for example XIC / VCN / XIU: 12.3% / 12.3% / 12.2%) |
| Risk ladder (median volatility) | Cash 3.2% < Fixed income 6.1% < Multi-asset 8.7% < Equity 13.2% |
| Leveraged fund | AGQ 63%, above every other fund (highest 27.9%) |
| Outliers | 1, explained (BUYW: covered call, short history) |

Full details are in `data/processed/qa_summary.md` and Part 5 of the notebook.

## What we found

1. **Currency hedging is not free risk reduction.** In this window, all 5 US hedged/unhedged pairs were *less* volatile unhedged (S&P 500: VFV 13.0% vs hedged VSP 15.5%), while all 3 Europe/EAFE pairs were more volatile unhedged. A likely reason: the Canadian dollar often weakens when US stocks fall, which softens the loss for an unhedged Canadian holder.
2. **USD cash is not risk-free for a Canadian investor.** A US T-bill fund (GUTB/U) moves about 0.2% a year in USD but 6.0% in CAD. JPST (5.8%) and ZUS/U (5.9%) are similar, close to a Canadian bond fund.
3. **"Diversified" does not mean the same thing everywhere.** XIC (Canada) is 18% energy and 35% financials. VFV (S&P 500) is 3.5% energy and 39% technology. Same label, very different contents.

These results come from one 5-year window and may not hold in other periods.

## Limitations

- Labels are based on fund names. Management style is unknown for about 36% of the funds and rebalancing for about 30%.
- Yahoo adjusted close only approximates total return.
- **Survivorship bias:** today's fund list plus the 36-month minimum favour older funds that survived.
- One 5-year window, which includes the 2022 rate shock.
- Sector weights are one snapshot (November 11, 2026), accurate to about ±2 points.
- Instructor file: AUM is in USD; the expense-ratio metric (MER or management fee) and the as-of date are not confirmed. 70 of the 100 expense ratios come from the file without an issuer check.

## How to rerun

```
pip install -r requirements.txt
jupyter notebook etf_catalogue.ipynb      # then Run All
```

The notebook runs offline from the saved files in a few minutes at most. Change settings only in `config.yaml`. Manual inputs (supplements, corrections, review notes, manual sector weights) live in `data/manual/`, each with a source link. The classification rule version is `v3.2-2026-11-09`; the later sector look-through added data, not new rules.

## Folder map

```
README.md                 this file
etf_catalogue.ipynb       the full pipeline: Setup and Parts 1 to 5
config.yaml               all settings: window, quotas, thresholds
requirements.txt          Python packages
src/                      name rules, rule tests, price, sector and file helpers
data/raw/                 instructor file and saved downloads (never edited)
data/manual/              hand inputs with sources: supplements, corrections, review notes, spot check
data/processed/           everything the notebook produces
```
