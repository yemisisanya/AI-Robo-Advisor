<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.

## What Lovable manages

Rules outside this block are the project's own. Change the pieces below in
Lovable, not by hand. With the [Lovable MCP](https://mcp.lovable.dev)
connected, `send_message` asks Lovable to do it; otherwise ask the user to
use the editor.

- **Database.** Do not add or edit `supabase/migrations/` or `drizzle/`.
  Ask Lovable to change the schema.
- **Generated files.** Do not edit a file whose header says it is automatically
  generated.
- **AI gateway.** Keep model calls on Lovable's gateway, and keep
  `LOVABLE_API_KEY` out of browser code.
- **Connectors.** Lovable provides native connectors. `list_connectors` shows
  which are enabled; `add_connector` only returns the dashboard link. When a
  connector is enabled, calls go through the connector gateway and need
  `LOVABLE_API_KEY`. When Lovable does not provide one, users can bring their
  own key and store it in Secrets.
- **Secrets.** Lovable manages them. Do not put secret values in the repo.
<!-- LOVABLE:END -->

## Portfolio integration
- Use `usePortfolio` for browser-started Robo-Kit requests, cancellation and debounce; keeping wake-up work outside SSR lets users see the pending banner.
- Keep only selection and input defaults in `portfolio-settings`; all financial metadata and results must flow through the API client.
- Render API portfolio fields in `PortfolioResults` without recreating explanations or projections; separating presentation keeps API values auditable.
- Use Recharts in `portfolio-charts` with positional semantic colours, and preserve API percentile endpoints through `portfolio-presentation`; charts must not estimate financial data or couple colours to tickers.
- Load methodology assumptions through `getAssumptions`, reuse loaded risk levels and portfolio dates, and link documentation through `API_BASE_URL`; do not duplicate numeric assumptions in panel copy.
- Request backtests in the mounted Past performance tab with cancellable debounced `useBacktest`; align API strategy histories by month without filling missing values, and show every strategy and its caveat.
- Retain strict checking except `noPropertyAccessFromIndexSignature` and `exactOptionalPropertyTypes`; the team-owned immutable API client uses dot-access on its environment record and an optional fetch body.
- Use `useAdvice` for browser-started questionnaire metadata and cancellable advice; only the API chooses questions, scores risk and supplies suggested portfolios. Disable direct optimization on the questionnaire page to avoid competing recommendations, and backtest the returned basket and risk level.
