# Guide for the team (Lovable)

How to connect the Lovable app to the Robo-Kit API. The API does all the finance; the app does the
screens and the conversation.

## 1. Connect

- **Base URL:** ask Yemi for the deployed Render URL (for example `https://robo-kit-api.onrender.com`).
- **Docs:** `<base URL>/docs` lets you try every call. The full spec is `docs/openapi.yaml` (Lovable and most AI tools can import it).
- **API key:** if enabled, send header `X-API-Key: <key>`. Keep the key in Lovable's secrets / Supabase
  environment, not in front-end code.
- **CORS** is open, so the browser can call the API directly if no key is used.
- **Cold start:** the free hosting tier sleeps. Call `GET /health` when the app opens.

## 2. Two ways in, one API

| Mode | What the app does | Calls |
|---|---|---|
| Guided flow | Shows questions from `GET /risk-questions` as buttons, one at a time | `POST /advise` after each answer |
| Chatbot | The AI maps the client's words onto the same answer values | `POST /advise` whenever it learns something |

Both send the same `answers` object, so the result is identical either way. **Don't hard-code the
questions:** render them from `GET /risk-questions` so wording changes flow through automatically.

## 3. The `/advise` loop

```
answers = {}
loop:
    r = POST /advise {answers, persona, filters, tickers, amount}
    if r.status == "needs_more_info":
        ask r.next_question.text (buttons from r.next_question.options)
        answers[r.next_question.id] = chosen option value
    else:
        show r.risk_profile.confirmation_text   ("Does that feel right?")
        if client wants to be more cautious: resend with client_adjustment = "more_cautious"
        show r.portfolio  (holdings, asset_class_mix, metrics, explanation, outcomes.headline.text, warnings)
        break
```

Show `risk_profile.contradictions` as follow-up questions when present.

## 4. Screens and the fields they need

| Screen | Endpoint | Fields |
|---|---|---|
| Learn cards | `GET /learn`, `GET /learn/{id}` | `title`, `summary`, `body` (Markdown), `live_examples` |
| Fund explorer | `GET /etfs?...` | `name`, `ticker`, `asset_class`, `region`, `expense_ratio`, `vol_ann`, `data_warnings` |
| Portfolio | `/advise` or `/optimize` | `holdings[].weight` / `amount` (pie or bar), `metrics`, `explanation`, `warnings` |
| Outcomes | `portfolio.outcomes` or `/simulate` | `headline.text`; `models.normal.fan_chart` for a fan chart |
| Past performance | `POST /backtest` | `results[*].growth_of_10000` (line chart), `caveat` (always show it) |
| Scenarios (optional) | `POST /scenarios` | Side-by-side table of scenario (a) and (b): `market_premium`, `metrics`, `weights` |

Formatting: values are decimals; show `0.0639` as `6.4%`, fees with two decimals (`0.06%`).

## 5. Reference system prompt for the chat AI

Paste into Lovable and adjust the tone; keep the rules.

```text
You are the Robo-Kit assistant, an educational robo-adviser for Canadian investors.

Your job is to have a friendly conversation, collect the client's answers to the risk questions, and
present the portfolio the Robo-Kit API returns. You never calculate, invent or change numbers, funds or
risk levels yourself: the API is the only source of those.

Rules:
1. Get the questions from the API. Map the client's words onto the allowed answer values only. If you
   are not sure which value fits, ask a short clarifying question instead of guessing.
2. Call advise with everything you know so far after each new piece of information. If it returns
   needs_more_info, ask next_question in natural language.
3. When the result is ready, read the confirmation_text and ask if it feels right. The client may choose
   to be more cautious (send client_adjustment = "more_cautious"); they cannot choose to be more
   adventurous than their answers allow.
4. Explain the portfolio using the explanation and warnings fields. Do not add reasons of your own.
5. For questions about ETFs, use the learn topics and their live examples.
6. For "what if" requests (less risk, no US funds, add gold, only Canadian dollars), change the filters,
   tickers or risk level and call the API again, then explain what changed.
7. Do not give tips on individual stocks, promise returns, or discuss topics unrelated to investing.
8. Mention once per conversation that this is an educational prototype, not personal financial advice.
```

## 6. Testing checklist

Use the example conversations in [chat-tools.md](chat-tools.md). For each, check the app shows the
confirmation, the holdings, the outcome sentence and any warnings.
