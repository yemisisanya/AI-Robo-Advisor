# Tests

```bash
pytest            # all tests
pytest -k risk    # just one area
```

| File | Checks |
|---|---|
| `test_data.py` | team rules: no zero-filling, AGQ ineligible, look-alike groups, stale-price flag, ticker lookup; T-bill rate aligned to the previous month |
| `test_estimation.py` | 50 random baskets give valid matrices; Ledoit-Wolf with more funds than months; CAPM betas and formula; both premium scenarios; no look-ahead |
| `test_optimizer.py` | Guard-rails hold; equity targets hit (30 / 60 / 90%); more aversion means less risk; relaxations reported |
| `test_risk.py` | Partial answers, capacity vs willingness, overrides, client adjustment, personas |
| `test_selection.py` | Filters, suggestions (small, eligible, distinct, Canadian-listed), basket checks |
| `test_simulate_backtest.py` | Reproducible, ordered outcome ranges; backtest is out of sample |
| `test_learn.py` | Topics load; live examples run |
| `test_openapi.py` | The committed Swagger spec is valid OpenAPI 3.1, matches the code, and every endpoint has a description and example |
| `test_api.py` | Status codes, response shapes, error codes, API key, scenario comparison, root redirects to Swagger |
| `test_performance.py` | Real-time budget: `/advise` p95 < 300 ms, `/optimize` p95 < 150 ms |
