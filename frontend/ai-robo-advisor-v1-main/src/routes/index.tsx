import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Loader2, Search, SlidersHorizontal } from "lucide-react";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { ClientProfile } from "@/components/client-profile";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { PortfolioResults } from "@/components/portfolio-results";
import { PortfolioMethodology } from "@/components/portfolio-methodology";
import { PastPerformance } from "@/components/past-performance";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { usePortfolio } from "@/hooks/use-portfolio";
import { useAdvice } from "@/hooks/use-advice";
import { pct } from "@/lib/api";

export const Route = createFileRoute("/")({
  head: () => ({ meta: [
    { title: "Deco-Robo — Your Canadian ETF portfolio" },
    { name: "description", content: "Build your investor profile with the Robo-Kit questionnaire and explore suggested Canadian ETF portfolios and outcomes." },
    { property: "og:title", content: "Deco-Robo — Your Canadian ETF portfolio" },
    { property: "og:description", content: "Explore Canadian ETF recommendations tailored to your API-driven investor profile, with allocations and projected outcomes." },
    { property: "og:type", content: "website" },
    { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Index,
});

export function Index() {
  const p = usePortfolio({ optimizeEnabled: false });
  const [ownFunds, setOwnFunds] = useState(false);
  const profile = useAdvice(p.amount, p.tickers, ownFunds);
  const recommendation = !profile.choosingPersona && profile.response?.status === "ok" ? profile.response : null;
  const result = recommendation?.portfolio ?? null;
  const amountInvalid = !Number.isFinite(Number(p.amount)) || Number(p.amount) <= 0;
  return <main className="min-h-screen bg-background">
    <header className="border-b border-border">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-5 sm:px-8">
        <div className="flex items-center gap-3"><div className="flex size-9 items-center justify-center rounded-md bg-primary text-xs font-bold text-primary-foreground">DR</div><span className="text-xl font-semibold text-primary">Deco-Robo</span></div>
        <span className="text-xs text-muted-foreground">{p.health ? `Data as of ${p.health.data_as_of}` : "Robo-Kit"}</span>
      </div>
    </header>
    <div className="mx-auto max-w-7xl px-4 pb-10 pt-6 sm:px-8">
      {p.waking && <div role="status" className="mb-6 flex items-center gap-2 rounded-md border border-border bg-secondary px-4 py-3 text-sm"><Loader2 className="size-4 shrink-0 animate-spin motion-reduce:animate-none" /><p>Waking up the optimizer, this can take up to a minute.</p></div>}
      <div className="mb-8"><p className="text-xs font-medium uppercase text-muted-foreground">Portfolio builder</p><h1 className="mt-2 text-3xl font-semibold">Your Canadian ETF portfolio</h1></div>
      <ClientProfile profile={profile} />
      <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)]">
        <div className="min-w-0 space-y-8">
          <section aria-labelledby="funds-title">
            <div className="flex flex-wrap items-center justify-between gap-2"><h2 id="funds-title" className="text-lg font-semibold">ETF selection</h2><span className="text-xs text-muted-foreground">{p.tickers.length} selected</span></div>
            <div className="mt-4 flex items-center gap-3"><Switch id="own-funds" checked={ownFunds} onCheckedChange={setOwnFunds} /><label htmlFor="own-funds" className="cursor-pointer text-sm font-medium">Use my own funds instead of the suggestion</label></div>
            <div className="mt-4 grid gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,0.8fr)]">
              <div className="relative"><Search className="pointer-events-none absolute left-3 top-2.5 size-4 text-muted-foreground" /><Input aria-label="Search ETFs" placeholder="Search ticker or name" value={p.search} onChange={(event) => p.setSearch(event.target.value)} className="pl-9" /></div>
              <Select value={p.assetClass} onValueChange={p.setAssetClass}><SelectTrigger aria-label="Asset class"><SelectValue placeholder="All asset classes" /></SelectTrigger><SelectContent><SelectItem value="all">All asset classes</SelectItem>{p.assetClasses.map((assetClass) => <SelectItem key={assetClass} value={assetClass}>{assetClass}</SelectItem>)}</SelectContent></Select>
            </div>
            {p.tickers.length > 0 && <div aria-label="Selected ETFs" className="mt-3 flex flex-wrap gap-1.5">{p.tickers.map((ticker) => <span key={ticker} className="rounded-sm bg-secondary px-2 py-1 text-xs font-medium">{ticker}</span>)}</div>}
            <div aria-busy={p.fundsLoading} className="mt-4 max-h-[32rem] overflow-y-auto border-y border-border">
              {p.fundsLoading ? <div role="status" className="flex min-h-32 items-center justify-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-4 animate-spin motion-reduce:animate-none" />Loading funds…</div> : !p.funds.length ? <p className="py-8 text-center text-sm text-muted-foreground">No funds found.</p> : p.funds.map((fund) => <label key={fund.ticker} htmlFor={`fund-${fund.ticker}`} className="flex cursor-pointer items-start gap-3 border-b border-border py-3 pr-2 last:border-0">
                <Checkbox id={`fund-${fund.ticker}`} aria-label={fund.ticker} checked={p.tickers.includes(fund.ticker)} onCheckedChange={() => p.toggleTicker(fund.ticker)} className="mt-1" />
                <div className="min-w-0 flex-1"><p className="font-semibold">{fund.ticker}</p><p className="mt-0.5 text-sm leading-relaxed text-muted-foreground">{fund.name}</p><p className="mt-1 text-xs text-muted-foreground">{fund.asset_class}</p></div>
                <div className="shrink-0 text-right"><p className="text-sm tabular-nums">{pct(fund.expense_ratio, 2)}</p><p className="mt-1 text-xs text-muted-foreground">Annual fee</p></div>
              </label>)}
            </div>
          </section>
          <details open className="border-y border-border py-4"><summary className="cursor-pointer font-semibold"><span className="inline-flex items-center gap-2"><SlidersHorizontal className="size-4" />Advanced settings</span></summary>
            <div className="mt-4"><div><label htmlFor="amount" className="text-sm font-medium">Amount in CAD</label><Input id="amount" type="number" min="0.01" step="any" inputMode="decimal" value={p.amount} onChange={(event) => p.setAmount(event.target.value)} aria-invalid={amountInvalid} aria-describedby={amountInvalid ? "amount-error" : undefined} className="mt-2" />{amountInvalid && <p id="amount-error" className="mt-2 text-xs text-destructive">Enter an amount greater than zero.</p>}</div>
            </div>
          </details>
        </div>
        <Tabs defaultValue="portfolio" className="min-w-0">
          <TabsList aria-label="Portfolio views" className="mb-3 w-full"><TabsTrigger value="portfolio" className="flex-1">Portfolio</TabsTrigger><TabsTrigger value="performance" className="flex-1">Past performance</TabsTrigger></TabsList>
          <TabsContent value="portfolio"><PortfolioResults result={result} pending={!profile.choosingPersona && profile.pending} errors={[...p.errors, ...profile.errors]} valid={profile.valid} emptyMessage="Complete your profile to see your portfolio." onRetry={() => { p.retry(); profile.retry(); }} /></TabsContent>
          <TabsContent value="performance"><PastPerformance tickers={recommendation?.selection.tickers ?? []} riskLabel={result?.risk_level.label ?? null} /></TabsContent>
          {recommendation && <p className="mt-5 text-xs leading-relaxed text-muted-foreground">{recommendation.disclaimer}</p>}
        </Tabs>
      </div>
      <PortfolioMethodology riskLevels={p.riskLevels} data={result?.data} />
    </div>
  </main>;
}
