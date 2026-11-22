import { AlertTriangle, Loader2, RefreshCw } from "lucide-react";
import { CartesianGrid, Line, LineChart, XAxis, YAxis } from "recharts";
import { Button } from "@/components/ui/button";
import { ChartContainer, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart";
import { useBacktest } from "@/hooks/use-backtest";
import { cad, pct, type RiskLevelLabel } from "@/lib/api";
import { performanceChartData } from "@/lib/portfolio-presentation";

const colors = ["var(--chart-2)", "var(--chart-3)", "var(--chart-1)", "var(--chart-4)", "var(--chart-5)"];
const color = (index: number) => colors[index % colors.length] ?? "var(--primary)";

export function PastPerformance({ tickers, riskLabel }: { tickers: string[]; riskLabel: RiskLevelLabel | null }) {
  const { result, pending, error, valid, retry } = useBacktest(tickers, riskLabel);
  const { series, points } = performanceChartData(result?.results ?? {});
  const config = Object.fromEntries(series.map((strategy, index) => [strategy.key, { label: strategy.name, color: color(index) }]));
  return <section aria-label="Past performance results" aria-busy={pending} className="min-w-0 rounded-lg border border-border bg-card p-5 sm:p-7">
    <h2 className="text-2xl font-semibold">Past performance</h2>
    {pending ? <div role="status" className="flex min-h-64 items-center justify-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-5 animate-spin motion-reduce:animate-none" />Loading past performance…</div>
      : error ? <div role="alert" className="mt-5 rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm text-destructive"><p>{error}</p><Button variant="outline" size="sm" onClick={retry} className="mt-3"><RefreshCw />Try again</Button></div>
      : !result ? <p className="py-20 text-center text-sm text-muted-foreground">{valid ? "Waiting for past performance…" : "Select at least 2 funds and a risk level."}</p>
      : <>
        <p className="mt-3 text-sm text-muted-foreground">{result.test_period.start} to {result.test_period.end} · {result.test_period.months} months</p>
        <h3 className="mt-6 font-semibold">Growth of {cad(10000)} CAD</h3>
        <ChartContainer aria-label="Past performance growth comparison chart" config={config} className="mt-4 h-80 w-full aspect-auto">
          <LineChart data={points} margin={{ top: 12, right: 8, bottom: 8, left: 0 }} accessibilityLayer>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="month" tickLine={false} axisLine={false} minTickGap={25} />
            <YAxis tickFormatter={(value: number) => cad(value)} width={80} tickLine={false} axisLine={false} />
            {series.map((strategy, index) => <Line key={strategy.key} type="linear" dataKey={strategy.key} name={strategy.name} stroke={color(index)} strokeWidth={2} strokeDasharray={index >= colors.length ? "5 3" : undefined} dot={points.length === 1} connectNulls={false} isAnimationActive={false} />)}
            <ChartTooltip content={<ChartTooltipContent labelFormatter={(_label, payload) => {
              const point = payload?.[0]?.payload as { month?: string } | undefined;
              return point?.month ?? "Month";
            }} formatter={(value, name) => <div className="flex flex-wrap justify-between gap-3"><span className="text-muted-foreground">{String(name)}</span><span className="font-medium tabular-nums">{cad(Number(value), 2)}</span></div>} />} />
          </LineChart>
        </ChartContainer>
        <ul aria-label="Performance chart legend" className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-xs text-muted-foreground">{series.map((strategy, index) => <li key={strategy.key} className="flex items-center gap-2"><svg width="20" height="6" aria-hidden="true"><line x1="0" y1="3" x2="20" y2="3" stroke={color(index)} strokeWidth="2" strokeDasharray={index >= colors.length ? "5 3" : undefined} /></svg>{strategy.name}</li>)}</ul>
        <p className="mt-5 flex items-start gap-2 rounded-md bg-warning p-4 text-xs leading-relaxed text-warning-foreground"><AlertTriangle className="mt-0.5 size-4 shrink-0" /><span>{result.caveat}</span></p>
        <div role="region" aria-label="Past performance figures" tabIndex={0} className="mt-6 overflow-x-auto focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring">
          <table className="w-full min-w-[560px] text-left text-sm"><caption className="sr-only">Past performance by strategy</caption><thead><tr className="border-b border-border text-xs text-muted-foreground"><th className="py-3 pr-4 font-medium">Strategy</th>{["Annual return", "Annual volatility", "Sharpe ratio", "Max drawdown"].map((label) => <th key={label} className="py-3 pl-4 text-right font-medium">{label}</th>)}</tr></thead>
            <tbody>{series.map((strategy) => <tr key={strategy.key} className="border-b border-border last:border-0"><th scope="row" className="py-4 pr-4 font-medium">{strategy.name}</th><td className="whitespace-nowrap py-4 pl-4 text-right tabular-nums">{pct(strategy.result.annual_return, 2)}</td><td className="whitespace-nowrap py-4 pl-4 text-right tabular-nums">{pct(strategy.result.annual_volatility, 2)}</td><td className="whitespace-nowrap py-4 pl-4 text-right tabular-nums">{strategy.result.sharpe_ratio.toFixed(3)}</td><td className="whitespace-nowrap py-4 pl-4 text-right tabular-nums">{pct(strategy.result.max_drawdown, 2)}</td></tr>)}</tbody>
          </table>
        </div>
      </>}
  </section>;
}