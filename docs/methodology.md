# Methodology

This is the reasoning behind the numbers, written for the report and for anyone checking the model.
Course references are to the Session 1 slides.

## 1. Inputs

Monthly total returns in CAD for 100 ETFs, November 2021 to October 2026, from the team. Returns
come from adjusted prices, so fees are already deducted. Gaps are never filled.

## 2. Which funds go in (selection)

1. **Eligibility:** leveraged and inverse funds are excluded (catalogue-only).
2. **Client filters:** region, currency, hedging, ESG, sectors, fees, passive only, crypto.
3. **Building blocks:** each risk level has a set of slots (for example Canadian equity, US equity,
   Canadian bonds, cash). For each slot, the best eligible fund is chosen: reliable prices first, then
   Canadian-listed, passive, full 60-month history, lower fee, larger fund.
4. **No look-alikes:** funds tracking the same index, or with monthly return correlation of 0.98 or more,
   count as one choice (for example VFV, ZSP and QUU are all US large-cap index funds).

## 3. Risk (covariance)

For the chosen basket:

1. **Common window:** keep only the months where every fund and the market proxy have returns (60 months
   for full-history funds, at least 36).
2. **Ledoit-Wolf shrinkage:** blend the sample covariance with a scaled identity matrix, with the blend
   weight chosen from the data (Ledoit and Wolf, 2004). This keeps the matrix well behaved with few months
   or near-duplicate funds.
3. **Annualize** (x 12) and **validate**: symmetric, finite, positive semidefinite.

## 4. Expected returns (CAPM)

Slide 42: only market risk is rewarded, so

```
E[r_i] = r_f + beta_i x (market premium)
```

- `r_f`: the **3-month Government of Canada T-bill yield** (Bank of Canada series V122531, monthly, last
  Wednesday of the month), as the professor recommended a short-term interest rate. CAPM uses the latest
  yield at the estimation date (2.53% in October 2026), because expected returns look forward; set
  `ROBO_RISK_FREE_BASIS=average` to use the window average (3.14%) instead. Each month's return is compared
  with the previous month's yield, the rate known when the month began, so nothing looks ahead.
- `beta_i`: from monthly returns in excess of the T-bill rate over the common window, against **XAW.TO**
  (global equity ex Canada).
- **Market premium, two scenarios** (the professor suggested showing both):
  - **(a) long-run: 5% a year** (default). A long-run assumption.
  - **(b) historical: about 9.3% a year**, what XAW actually earned over T-bills from November 2021 to
    October 2026, measured over the same window as the betas. An unusually strong period, so every fund
    looks better and the optimizer leans to stocks.

  `POST /scenarios` returns both side by side. At the balanced level, expected return rises from about
  5.9% to 9.6% and stocks from 60% to the 70% guard-rail. The other levels move the same way.

Why not historical averages? Five years is too short and noisy (slide 61: "estimation error is the real
problem"). A 2x silver fund averaged +26% a year; a bond fund under 1%. CAPM ties each fund's expected
return to the market risk it carries. A blend with history is available (`ROBO_HISTORY_BLEND`), off by
default.

**How well CAPM fits this data:** global equity funds explain about 69% of equity funds' monthly moves.
Higher-beta funds did earn more, but the relationship is flatter than CAPM predicts (beta explains about
12% of differences in average returns), a common finding and a useful chart for slide 43's question.

## 5. Optimization

Quadratic utility of a risk-averse investor (slide 42):

```
maximize   w'mu - (lambda / 2) w' Sigma w
subject to sum(w) = 1,  0 <= w_i <= max weight          (fully invested, no short selling)
           equity_min <= equity share <= equity_max
           bonds + cash >= minimum cushion
           caps on cash, commodities, real estate, sector / theme funds
```

`lambda` is the **risk aversion parameter** required by the assignment. Each level's lambda is calibrated
(`scripts/calibrate.py`) so that, on its suggested basket and without the equity guard-rails, the
optimizer lands on the target stock share:

| Level | Risk aversion | lambda | Target stocks |
|---|---|---|---|
| Cautious | high | 11.2 | 30% |
| Balanced | mid | 6.1 | 60% |
| Adventurous | low | 4.1 | 90% |

The guard-rails then keep any basket inside a sensible range. **Equity share** uses look-through: a
balanced fund like VBAL counts as about 62% stocks. If a client's own basket cannot meet a guard-rail (for
example an adventurous client who picks only bond funds), the fewest, least important guard-rails are
relaxed and each one is reported.

**Cash cap.** With CAPM and near-riskless cash, mean-variance prefers cash plus stocks over bonds
(two-fund separation): an uncapped balanced portfolio held a third in cash. Caps of 25% / 10% / 5% make
bonds the cushion, as clients and the industry expect.

## 6. Range of outcomes (simulation)

Slides 38 to 39 simulate correlated returns with a Cholesky factor. For fixed weights rebalanced monthly,
the portfolio's monthly return is normal with mean `w'mu/12` and variance `w'Sigma w/12`, so it is drawn
directly (identical result, much faster). A second model resamples the portfolio's real monthly returns
(re-centred on the model's mean) to keep the fat tails of real markets. The headline uses whichever model
gives the worse 1-in-20 year. 10,000 paths, fixed seed, so results are reproducible.

## 7. Backtest

Walk-forward and out of sample: estimate on months up to a date, hold the weights for a quarter, step
forward, repeat. First 36 months for training, about 23 months of testing, compared with a 60/40 mix
(XIC, XAW, ZAG), VBAL and equal weights. Sharpe ratios use the T-bill rate actually earned over the test period. Two years is short: present it as a
sense-check (slide 50).

## 8. Limitations

- One five-year window that includes the 2022 rate shock (stocks and bonds fell together, which raises
  bond betas).
- Survivorship bias: only funds that exist today and have 36+ months of history.
- Adjusted prices approximate total return; some funds have stale prices on thin listings.
- CAPM with one factor; a multi-factor model (APT, slides 44 to 47) is a possible extension.
- Normal returns understate crashes; the bootstrap model partly offsets this.
