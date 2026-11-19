# Chat tools

Tool definitions for the chat AI (function calling). Each tool maps to one endpoint. Parameter schemas
come straight from [openapi.json](openapi.json); the descriptions below are what to give the model.

| Tool | Endpoint | Description for the model |
|---|---|---|
| `get_risk_questions` | `GET /risk-questions` | The risk questions, why each is asked, and the only allowed answer values |
| `advise` | `POST /advise` | Send the client's answers so far (plus persona, filters, chosen funds, amount). Returns the next question to ask, or the full recommendation |
| `list_personas` | `GET /personas` | Preset client types; use one when the client clearly fits (for example "I'm retired") |
| `search_etfs` | `GET /etfs` | Find funds by asset class, region, currency, ESG, fee, or name |
| `get_etf` | `GET /etfs/{ticker}` | Details for one fund |
| `optimize` | `POST /optimize` | Re-weight a specific set of funds at a risk level (for "what if" requests) |
| `simulate` | `POST /simulate` | Range of outcomes over a number of years for given weights |
| `backtest` | `POST /backtest` | How the strategy would have done in the last two years versus simple benchmarks |
| `list_learn_topics` | `GET /learn` | ETF education topics |
| `get_learn_topic` | `GET /learn/{id}` | One topic's text and live examples |

## Example conversations (also the test script)

### 1. A pensioner

> **Client:** I'm 68 and retired. I live partly off my savings and want them to last.
>
> **AI:** calls `advise` with `persona: "pensioner"`. Gets `next_question: emergency_fund`, then
> `drop_reaction` and `range_choice`, which the persona never pre-fills.
>
> **Client:** I have about six months of expenses aside. If things fell 20% I'd probably sell some. The
> narrowest range, please.
>
> **AI:** maps to `gte3m`, `sell_some`, `a`; calls `advise`; reads the cautious `confirmation_text`;
> presents holdings (bonds, cash, a dividend income fund), the outcome sentence and the covered-call note.

Check: level is cautious; a dividend income fund is included; warnings are shown.

### 2. A nervous first-time investor

> **Client:** I've never invested. I want growth but honestly a big drop would scare me into selling
> everything.
>
> **AI:** maps `experience: none`, `goal: growth`, `drop_reaction: sell_all`; keeps asking until complete.
> The response has a contradiction ("You'd like growth, but a big fall would be hard to sit through...");
> the AI asks it.

Check: level is no higher than balanced; the contradiction is asked, not ignored.

### 3. "What's an ETF?"

> **Client:** Before we start, what even is an ETF?
>
> **AI:** calls `get_learn_topic("what-is-an-etf")`, answers from `summary` and `body`, adds a live example
> ("XIC.TO gives exposure to the whole Canadian stock market for 0.06% a year"), offers `how-etfs-work`.

Check: the answer uses the topic text, not the model's own knowledge.

### 4. Changing their mind halfway

> **Client** (after seeing a balanced portfolio): Actually, can we avoid US-dollar funds and make it a
> bit safer?
>
> **AI:** calls `advise` again with the same answers, `filters: {"cad_only": true}` and
> `client_adjustment: "more_cautious"`; explains what changed (risk level, funds, outcome range).

Check: the new level is cautious; every fund trades in CAD; the AI explains the change.
