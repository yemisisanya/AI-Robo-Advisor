# API-only portfolio update
- [x] Replace local datasets and calculations with the Robo-Kit API.
- [x] Add health banner, fund filters, API risk choices, amount and horizon inputs, and debounced results.
- [x] Remove obsolete financial constants throughout the codebase.
- [x] Verify API calls, input rules, error handling, and desktop/mobile rendering; leave api.ts unchanged.

# Portfolio response presentation
- [x] Add allocation, asset-class mix and normal-model fan charts using API values.
- [x] Expand holdings and figures; show explanations, amber warnings and data footnote.
- [x] Verify numeric mappings and live desktop/mobile presentation.

# Methodology panel
- [x] Show API risk levels, assumptions, shared data window, utility, eligibility and limitations with a documentation link.
- [x] Verify live API values and desktop/mobile panel rendering.

# Past performance
- [x] Add a tab that requests the current tickers and risk level from backtest.
- [x] Show every returned strategy as a line and table row, with the API caveat under the chart.
- [x] Test current-selection updates and verify live desktop/mobile results.

# Client questionnaire
- [x] Replace risk controls with API personas, questions, advice, confirmation and back/start-over controls.
- [x] Connect optional client funds, suggested picks, API portfolio and response disclaimer.
- [x] Test questionnaire rules and verify the live flow while preserving api.ts.