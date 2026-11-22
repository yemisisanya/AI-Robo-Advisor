import { useEffect, useState } from "react";
import { ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { API_BASE_URL, ApiError, DISCLAIMER, getAssumptions, pct, type Assumptions, type DataInfo, type RiskLevel } from "@/lib/api";

export function PortfolioMethodology({ riskLevels, data }: { riskLevels: RiskLevel[]; data?: DataInfo }) {
  const [assumptions, setAssumptions] = useState<Assumptions | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError(null);
    getAssumptions({ signal: controller.signal }).then((value) => {
      if (!controller.signal.aborted) setAssumptions(value);
    }).catch((reason: unknown) => {
      if (!controller.signal.aborted) setError(reason instanceof ApiError ? reason.message : "Could not load the API assumptions. Please try again.");
    });
    return () => controller.abort();
  }, [retry]);
  return <details className="mt-8 border-y border-border py-5">
    <summary className="cursor-pointer text-lg font-semibold">Methodology &amp; assumptions</summary>
    <div aria-label="Methodology & assumptions" className="mt-5 grid gap-6 text-sm leading-relaxed sm:grid-cols-2">
      <div><h3 className="font-semibold">Utility</h3><p className="mt-2 text-muted-foreground">Maximize w′μ − (λ/2) w′Σw. Weights sum to 100%, with no short selling.</p></div>
      <div><h3 className="font-semibold">Risk levels</h3>{riskLevels.length ? <ul className="mt-2 space-y-2 text-muted-foreground">{riskLevels.map((level) => <li key={level.key}><span className="font-medium text-foreground">{level.label}</span>: λ {level.risk_aversion}, about {pct(level.target_equity, 0)} stocks, max {pct(level.max_weight, 0)} per fund.</li>)}</ul> : <p className="mt-2 text-muted-foreground">Waiting for API risk levels.</p>}</div>
      {error ? <div role="alert" className="sm:col-span-2 text-destructive"><p>{error}</p><Button variant="outline" size="sm" onClick={() => setRetry((value) => value + 1)} className="mt-2">Try again</Button></div> : !assumptions ? <p role="status" className="text-muted-foreground sm:col-span-2">Loading API assumptions…</p> : <>
        <div><h3 className="font-semibold">Expected returns</h3><p className="mt-2 text-muted-foreground">{assumptions.expected_returns}. Risk-free source: {assumptions.risk_free_source}, currently {pct(assumptions.risk_free_rate, 2)}. Long-run market premium: {pct(assumptions.scenarios.long_run.market_premium, 0)}. Market proxy: {assumptions.market_proxy}.</p></div>
        <div><h3 className="font-semibold">Risk</h3><p className="mt-2 text-muted-foreground">Covariance of monthly CAD total returns over the funds’ shared months. {assumptions.covariance}.{data && <> Shared window: {data.window_start} to {data.window_end} ({data.months_used} months).</>}</p></div>
      </>}
      <div><h3 className="font-semibold">Fund eligibility</h3><p className="mt-2 text-muted-foreground">Leveraged and inverse ETFs are listed in the API catalogue but cannot be optimized.</p></div>
      <div><h3 className="font-semibold">Limitations</h3><p className="mt-2 text-muted-foreground">Historical data, not a guarantee of future returns. No taxes or trading costs. {DISCLAIMER} Not investment advice.</p></div>
      <div className="sm:col-span-2"><Button asChild variant="link" className="h-auto p-0"><a href={`${API_BASE_URL}/docs`} target="_blank" rel="noopener noreferrer">API documentation<ExternalLink aria-hidden="true" /></a></Button></div>
    </div>
  </details>;
}