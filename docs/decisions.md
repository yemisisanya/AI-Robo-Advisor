# Decision log

Judgement calls, why they were made, and where to change them. Items 1, 3, 4, 5 and 16 were put to the
professor (November 2026); his answers are in the Status column.

| # | Decision | Why | Where | Status |
|---|---|---|---|---|
| 1 | Expected returns from CAPM, not historical means | Five years is too short; historical means chase recent winners (slide 61) | `app/core/estimation.py` | Confirmed: CAPM is enough |
| 2 | Market proxy XAW.TO | Explains equity funds as well as VEQT / XEQT (about 69%) and far better than Canada-only or US-only funds | `ROBO_MARKET_PROXY` | Team (data check) |
| 3 | Market premium: scenario (a) long-run 5% (default) and (b) historical about 9.3% | The sample's 9% reflects an unusually strong period; the professor suggested showing both | `ROBO_MARKET_PREMIUM`, `ROBO_SCENARIO`, `POST /scenarios` | Confirmed |
| 4 | Risk-free rate = 3-month T-bill yield (Bank of Canada V122531); latest value in CAPM, monthly series for betas | The professor asked for a short-term interest rate (CASH.TO was used before; it stays as an investable cash fund) | `ROBO_RISK_FREE_FILE`, `ROBO_RISK_FREE_BASIS` | Confirmed |
| 5 | Risk levels target 30 / 60 / 90% stocks | Standard cautious / balanced / growth splits | `app/core/profiles.py` | Confirmed: our choice |
| 6 | Ledoit-Wolf covariance on the basket's common window | team rules 2 to 4; stable with few months and look-alike funds | `estimation.py` | Agreed with team |
| 7 | Leveraged funds catalogue-only | Daily reset, not for long-term holding | `data.py` (eligibility) | Agreed with team |
| 8 | Optimizer sees 4 to 10 funds via building blocks | Speed, stability, explainability | `selection.py` | Team |
| 9 | Prefer Canadian-listed funds when choosing a block's fund | Clients are Canadian; avoids USD trading and FX conversion | `selection._rank` | Team |
| 10 | Look-alike rule: correlation >= 0.98 or same exposure key | The team's `exposure_key` misses some twins (QUU, TPU) | `app/config.py` (`lookalike_correlation`) | Team |
| 11 | Cash caps 25 / 10 / 5% | Without them mean-variance holds cash instead of bonds | `profiles.py` | Team |
| 12 | Capacity vs willingness, the more cautious wins | Standard suitability practice | `risk.py` | Team |
| 13 | Flag exact 0% months as stale prices | Audit found stale prices on thin listings (ZGEQ.NE) | `data.py` | Team |
| 14 | Simulation headline uses the worse of normal and bootstrap | Normal returns understate crashes | `simulate.py` | Team |
| 15 | Backtest: 36 months training, quarterly rebalancing | Longest training window that still leaves about two years of testing | `backtest.py` | Team |
| 16 | No short selling, a cap per fund, minimum bonds and cash for cautious clients | Basic guard-rails | `profiles.py` | Confirmed: reasonable |
