# Task 2: ETF dataset and classification, method and quality checks

## Data

Source: the instructor's global ETF master file (3,110 products across 4 sheets), of which 1,663 are Canadian- or US-listed. The file contains almost no domestic Canadian equity or bond index funds, so 8 Canadian core funds were added from issuer websites. Prices: Yahoo Finance adjusted close (an approximation of total return), saved locally so every result can be reproduced offline. FX: Bank of Canada FXUSDCAD. Expense ratios: 18 are issuer MERs checked on a stated date, 12 are source-file values that matched the issuer in the spot check, and 70 are source-file values whose metric is unconfirmed (for some funds the source shows the management fee rather than the MER).

## Classification

Labels come from documented rules applied to fund names (rule version v3.2-2026-11-09), tested on 36 known traps such as 'Bullion' vs 'Bull' and brand names like 'Global X'. When a name gives no evidence, the label is 'Unknown' or 'likely' rather than a guess. 25 field-level corrections were applied from issuer documents, each with a source link and a check that the old value still matches; labels that depend on corrected fields (derivatives, rebalancing) are recomputed.

## Selection

Eligible funds: Canadian or US listing, ETF, expense ratio available, AUM of at least US$50M (837 funds). Quotas across 23 buckets; within each bucket the largest funds come first, Canadian listings are preferred, at most 2 funds track the same exposure, and every fund needs at least 36 monthly returns. 120 candidates were considered and 115 reached the price-history check; 20 were skipped (short history: 15, exposure cap: 5). Result: 100 funds, 78 Canadian-listed and 22 US-listed.

## Returns and volatility

Monthly total returns in CAD; USD-priced funds converted at the Bank of Canada rate on each fund's last trading day of the month. A month-end price is withheld if the last trade is more than 7 days old (FEQT CN). Volatility = sample standard deviation × √12 over each fund's own window (36 to 60 months). Bands: Low < 8% (29 funds), Medium 8% to 15% (41), High > 15% (30). Median volatility: Cash 3.2% (n=2), Fixed Income 6.1% (n=25), Multi-Asset 8.7% (n=2), Equity 13.2% (n=59), Real Estate 16.2% (n=6), Commodity 17.1% (n=5).

## Sector look-through

For the 67 stock-holding funds (equity, multi-asset, real estate), sector weights come from Yahoo Finance in the Morningstar sector scheme (snapshot downloaded 2026-11-11; Yahoo gives no as-of date). 1 fund(s) without Yahoo data use the issuer's GICS breakdown mapped to the same names. Catalogue weights are a share of the whole fund, using each fund's stock share, so balanced funds are not overstated. Funds tracking the same index differ by at most 1.8 points in any sector, so the weights are approximate to about that level. Example: energy is 18% of XIC but 3% of VFV, although both are labelled 'Diversified'.

## Quality checks

Automated checks pass in every part (row reconciliation, unique IDs, no missing FX, return counts consistent across parts). A stratified manual check of 20 funds against issuer documents (100 minutes) covered 18 funds still in the final sample (the others left the sample). Fields with no differences: trading currency, leverage, asset type, region. Differences found at the check: management style 17/20, expense ratio 16/20. Some values the check had accepted changed afterwards, through the follow-up issuer review or a later rule update (hedging: 5, derivatives: 2). The follow-up review also kept the source expense ratio for 2 funds where an earlier correction had used the wrong share class. A 'correct' mark on an Unknown or Not stated label means the label honestly showed missing evidence; it does not confirm the issuer value. Sanity tests: 11 of 12 passed outright; 1 outlier test explained. BUYW US: 5.8% CAD volatility is low for equity but expected: covered-call writing caps upside and Yahoo history starts Sep 2022, after most of the 2022 sell-off. Issuer 3-yr std dev to 2026-09-30 is 3.03% (USD); our USD figure for the same window is 3.10%. The rest of the gap to CAD comes from USD/CAD.

## Finding worth showing the panel

For a Canadian investor, currency hedging did not automatically reduce risk in this window: in 5 of 5 US pairs the unhedged version was less volatile, while European/EAFE pairs showed the opposite. A US-dollar cash-like fund carries about the same volatility in CAD as a Canadian bond fund, purely from currency. One 5-year window only.

## Handoff to the optimizer (Q4)

returns_wide.csv leaves gaps blank. Only 33 months are complete for all 99 optimizer-eligible funds, and a pairwise covariance has 11 negative eigenvalues, so it is not a valid risk model. Even the 88 full-history funds give a covariance of rank 59 from 60 months (more funds than months). Q4 should pick a common window, use a shrinkage estimator (for example Ledoit-Wolf) or a smaller fund set, check the matrix is positive semidefinite, and never fill gaps with zero. USD-priced cash and ultra-short funds are not risk-free for a CAD investor (JPST US 5.8%, ZUS/U CN 5.9%, GUTB/U CN 6.0% volatility in CAD), so Q4 should not use them as the risk-free asset. optimizer_eligible = Yes means the fund passed the history and non-leverage screens; it is not an investor-suitability decision.

## Limitations

Labels are name-based: management style is Unknown for 36% and rebalancing for 30% of the selected funds, and 'None indicated' for leverage or derivatives means the name is silent, not that the issuer confirmed none. Yahoo adjusted close only approximates total return. Requiring 36+ months of history and today's fund list favours older, surviving funds (survivorship bias). Results come from one window that includes the 2022 rate shock. The source file's AUM is in USD; its expense-ratio metric, YTD return currency and as-of date are unconfirmed.
