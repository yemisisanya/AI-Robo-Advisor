# Deco-Robo front end

The client-facing app for the Robo-Kit prototype, built in Lovable (React, TypeScript). A client answers
eight questions, gets a risk level, and sees a diversified portfolio of Canadian-listed ETFs with weights,
expected return, risk, a range of outcomes and a plain-English explanation.

> Educational prototype, not personal financial advice.

| | Link |
|---|---|
| **Live app** | <https://ai-robo-advisor-v1.lovable.app> |
| **Live API (Swagger)** | <https://robo-kit-api.onrender.com/docs> |
| **API status** | <https://robo-kit-api.onrender.com/health> |

The API runs on Render's free plan. If it has been idle, the first load takes up to a minute (the app
shows "Waking up the optimizer"). Opening the status link first avoids the wait.

## How it fits with the API

```
 Client ──► Deco-Robo app (this folder)                 screens and conversation only, no maths
                │  src/lib/api.ts  (the only file that talks to the API)
                ▼
            Robo-Kit API (this repo: app/, data/, docs/)   all the finance
```

The app never calculates or hard-codes a number. Every risk level, fund, weight and figure on screen comes
from the API, so the same answers always give the same portfolio, and every result can be checked in Swagger.

## Try it (about two minutes)

1. Open the live app. Skip the "typical client" step.
2. Answer: **7 to 15 years**, **No** withdrawals, **3 months or more** saved, **Steady** income,
   **Wait for it to recover**, **$9,200 to $12,100**, **A balance of growth and safety**, **Some** experience.
3. You should see **Balanced (λ = 6.1)**: QUU 35%, VAB 19.3%, XEF 11.7%, VEE 10.6%, CASH 10%, VBU 9.9%,
   VCN 3.7%, expected return 5.91%, volatility 8.06%.
4. Click **I'd prefer to be more cautious**: the level drops to **Cautious (λ = 11.2)**, about 30% stocks.
5. Turn on **Use my own funds** to optimize your own selection instead of the suggested basket.

The same answers sent to `POST /advise` in Swagger give an identical result.

## Where things are

```
frontend/
  src/lib/api.ts      typed client for every API endpoint (base URL, errors, formatting helpers)
  src/routes/         the app's page
  src/components/     UI components
```

Method, assumptions and limitations are documented once, for the whole project, in `../docs/methodology.md`
and `../docs/decisions.md`.

## Source of truth

This folder is a snapshot of the Lovable project, which syncs to
`github.com/saritapandasp3-creator/ai-robo-advisor-v1`. Changes are made in Lovable and copied here.
