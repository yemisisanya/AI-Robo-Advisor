import { AlertTriangle, Loader2, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { AllocationChart, AssetMixChart, OutcomesChart } from "@/components/portfolio-charts";
import { cad, pct, type Portfolio } from "@/lib/api";
import { orderedHoldings } from "@/lib/portfolio-presentation";

export function PortfolioResults({ result, pending, errors, valid, onRetry, emptyMessage }: { result: Portfolio | null; pending: boolean; errors: string[]; valid: boolean; onRetry: () => void; emptyMessage?: string }) {
  const holdings = result ? orderedHoldings(result.holdings) : [];
  return (
    <section aria-label="Portfolio results" aria-busy={pending} className="min-w-0 rounded-lg border border-border bg-card p-5 sm:p-7">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div><p className="text-xs font-medium uppercase text-muted-foreground">Robo-Kit</p><h2 className="mt-1 text-2xl font-semibold">Your portfolio</h2></div>
        {result && <span className="rounded-md bg-secondary px-3 py-1 text-sm font-medium">{result.risk_level.label} · λ = {result.risk_level.risk_aversion}</span>}
      </div>
      {errors.length > 0 && <div role="alert" className="mt-5 rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm text-destructive">
        <div className="flex items-start gap-2"><AlertTriangle className="mt-0.5 size-4 shrink-0" /><div className="min-w-0 space-y-2">{[...new Set(errors)].map((error) => <p key={error} className="break-words">{error}</p>)}</div></div>
        <Button variant="outline" size="sm" onClick={onRetry} className="mt-3"><RefreshCw />Try again</Button>
      </div>}
      {pending ? <div role="status" className="flex min-h-64 flex-col items-center justify-center gap-3 text-muted-foreground"><Loader2 className="size-6 animate-spin motion-reduce:animate-none" /><p>Optimizing your portfolio…</p></div>
        : !result ? <div className="flex min-h-64 items-center justify-center text-center text-sm text-muted-foreground"><p>{errors.length ? "Your portfolio is unavailable right now." : emptyMessage ?? (!valid ? "Select at least 2 funds and enter a valid amount and horizon." : "Waiting for your portfolio…")}</p></div>
        : <>
          <p className="mt-4 text-sm text-muted-foreground">Amount · <span className="font-medium text-foreground">{cad(result.outcomes.amount)} CAD</span></p>
          <dl className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3">
            <Metric label="Expected annual return" value={pct(result.metrics.expected_return, 2)} />
            <Metric label="Annual volatility" value={pct(result.metrics.volatility, 2)} />
            <Metric label="Sharpe ratio" value={result.metrics.sharpe_ratio.toFixed(3)} />
            <Metric label="Equity share" value={pct(result.metrics.equity_share, 2)} />
            <Metric label="Weighted annual fee" value={pct(result.metrics.weighted_fee, 2)} />
            <Metric label="Bad-year return" value={pct(result.metrics.bad_year_return, 2)} />
          </dl>
          <div className="mt-6 border-t border-border pt-5"><h3 className="font-semibold">Allocation</h3><AllocationChart holdings={holdings} /></div>
          {result.warnings.length > 0 && <ul aria-label="Portfolio warnings" className="mt-4 space-y-2 rounded-md border border-warning-foreground/20 bg-warning p-4 text-xs leading-relaxed text-warning-foreground">{result.warnings.map((warning, index) => <li key={index} className="flex items-start gap-2"><AlertTriangle className="mt-0.5 size-4 shrink-0" /><span>{warning}</span></li>)}</ul>}
          <div className="mt-6 overflow-x-auto rounded-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring" tabIndex={0} role="region" aria-label="Full ETF holdings table">
            <table className="w-full min-w-[850px] text-left text-xs">
              <caption className="sr-only">ETF holdings, allocations and risk figures returned by Robo-Kit</caption>
              <thead><tr className="border-b border-border text-muted-foreground">{["Ticker", "Name", "Asset class", "Weight", "Amount · CAD", "Expected return", "Volatility", "Risk contribution"].map((label, index) => <th key={label} scope="col" className={`pb-3 pr-4 font-medium ${index > 2 ? "text-right" : "text-left"}`}>{label}</th>)}</tr></thead>
              <tbody>{holdings.map((holding) => <tr key={holding.ticker} className={`border-b border-border last:border-0 ${holding.weight === 0 ? "text-chart-zero" : "text-foreground"}`}>
                <td className="whitespace-nowrap py-3 pr-4 font-semibold">{holding.ticker}</td>
                <td className="min-w-44 max-w-56 py-3 pr-4 leading-relaxed">{holding.name}</td>
                <td className="py-3 pr-4">{holding.asset_class}</td>
                <td className="whitespace-nowrap py-3 pr-4 text-right tabular-nums">{pct(holding.weight, 2)}</td>
                <td className="whitespace-nowrap py-3 pr-4 text-right tabular-nums">{cad(holding.amount, 2)}</td>
                <td className="whitespace-nowrap py-3 pr-4 text-right tabular-nums">{pct(holding.expected_return, 2)}</td>
                <td className="whitespace-nowrap py-3 pr-4 text-right tabular-nums">{pct(holding.volatility, 2)}</td>
                <td className="whitespace-nowrap py-3 pr-4 text-right tabular-nums">{pct(holding.risk_contribution, 2)}</td>
              </tr>)}</tbody>
            </table>
          </div>
          <div className="mt-6 border-t border-border pt-5"><h3 className="font-semibold">Asset-class mix</h3><AssetMixChart mix={result.asset_class_mix} /></div>
          <div className="mt-6 border-t border-border pt-5"><h3 className="font-semibold">Why these weights</h3><ul className="mt-3 list-disc space-y-3 pl-5 text-sm leading-relaxed text-muted-foreground">{result.explanation.map((text, index) => <li key={index}>{text}</li>)}</ul></div>
          <div className="mt-6 border-t border-border pt-5"><h3 className="font-semibold">Range of outcomes</h3><p className="mt-3 text-sm leading-relaxed text-muted-foreground">{result.outcomes.headline.text}</p><OutcomesChart points={result.outcomes.models.normal.fan_chart} /></div>
          {(result.removed_duplicates.length > 0 || result.suggestions.length > 0) && <ul className="mt-6 space-y-2 border-t border-border pt-5 text-xs leading-relaxed text-muted-foreground">{result.removed_duplicates.map((duplicate) => <li key={duplicate.ticker}>{duplicate.ticker}: {duplicate.reason} · Kept {duplicate.kept}</li>)}{result.suggestions.map((suggestion, index) => <li key={index}>{suggestion}</li>)}</ul>}
          <p className="mt-6 border-t border-border pt-5 text-xs leading-relaxed text-muted-foreground">Data: monthly CAD total returns, {result.data.window_start} to {result.data.window_end} ({result.data.months_used} months). Risk-free rate {pct(result.data.risk_free_rate, 2)} ({result.data.risk_free_source}). {result.data.scenario_label}.</p>
        </>}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return <div className="min-w-0 rounded-md bg-muted/50 px-3 py-4"><dt className="min-h-8 text-xs text-muted-foreground">{label}</dt><dd className="mt-1 break-words text-xl font-semibold tabular-nums">{value}</dd></div>;
}
