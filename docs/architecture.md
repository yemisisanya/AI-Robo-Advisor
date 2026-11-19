# Architecture

```mermaid
flowchart LR
    subgraph Lovable app
        UI[Guided flow screens]
        Chat[Chat AI]
    end
    subgraph Robo-Kit API
        Advise[/advise/]
        Risk[/risk-questions, /risk-profile/]
        ETFs[/etfs, /suggest/]
        Port[/optimize, /simulate, /backtest/]
        Learn[/learn/]
        Engine[(Engine: data, estimation, optimizer)]
    end
    Data[(data/ CSVs, loaded once)]
    Content[(content/learn Markdown)]

    UI --> Risk & ETFs & Port & Learn
    Chat -->|tool calls| Advise & Learn & ETFs & Port
    Advise --> Engine
    Risk --> Engine
    ETFs --> Engine
    Port --> Engine
    Data --> Engine
    Content --> Learn
```

## Responsibilities

| Layer | Owns | Does not do |
|---|---|---|
| **Lovable app** (team) | Screens, conversation, tone, turning free text into structured answers, calling tools | Scoring, choosing funds, any maths |
| **Robo-Kit API** (this repo) | Questionnaire, scoring, filters, fund choice, optimization, simulation, explanations, education content | Parsing free text, holding conversation state |

The API is **stateless and deterministic**: the same request always gives the same answer, so every
client is treated the same way and results can be reproduced in the report. Conversation state lives in
the chat; the chat sends everything it knows on each `/advise` call.

## Why the optimizer never sees all 99 funds

The funnel keeps each request small and fast, and the portfolios explainable:

```
99 eligible funds ──filters──► ~20 to 99 ──one per building block──► 4 to 10 funds ──► optimizer
```

With 60 months of data, optimizing across dozens of near-identical funds would pick noisy winners and
split money arbitrarily between twins. Building blocks give a stable, diversified basket that is easy to
justify; the optimizer then decides **how much** to hold of each.

## Performance

- Data (100 funds x 60 months) and content load once at start-up (about 0.1 s).
- Per request: a covariance and a small quadratic programme on 4 to 10 funds, plus 2 x 10,000 simulated
  paths. Typical `/advise` 50 to 150 ms; the question step under 5 ms. Enforced by `tests/test_performance.py`.
- Backtests are cached per basket and risk level.
- Every response carries an `X-Response-Time-ms` header.
