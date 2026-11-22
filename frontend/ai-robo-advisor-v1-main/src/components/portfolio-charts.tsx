import { Area, Bar, BarChart, CartesianGrid, Cell, ComposedChart, Line, Pie, PieChart, XAxis, YAxis } from "recharts";
import { ChartContainer, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart";
import { cad, pct, type FanChartPoint, type Holding } from "@/lib/api";
import { fanChartData } from "@/lib/portfolio-presentation";

const colors = ["var(--chart-2)", "var(--chart-3)", "var(--chart-1)", "var(--chart-4)", "var(--chart-5)"];
const chartColor = (index: number) => colors[index % colors.length] ?? "var(--primary)";

export function AllocationChart({ holdings }: { holdings: Holding[] }) {
  const active = holdings.filter((holding) => holding.weight > 0);
  return <div className="mt-4 grid items-center gap-4 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
    <ChartContainer aria-label="Holdings allocation donut chart" config={{ weight: { label: "Weight" } }} className="h-60 w-full aspect-auto">
      <PieChart accessibilityLayer><Pie data={active} dataKey="weight" nameKey="ticker" innerRadius="58%" outerRadius="85%" paddingAngle={1} stroke="var(--card)" isAnimationActive={false}>
        {active.map((holding, index) => <Cell key={holding.ticker} fill={chartColor(index)} />)}
      </Pie><ChartTooltip content={<ChartTooltipContent formatter={(value, name) => <span>{String(name)} · {pct(Number(value), 2)}</span>} />} /></PieChart>
    </ChartContainer>
    <ul className="space-y-2 text-sm">{holdings.map((holding, index) => <li key={holding.ticker} className={`flex items-center justify-between gap-3 ${holding.weight === 0 ? "text-chart-zero" : "text-foreground"}`}>
      <span className="flex items-center gap-2"><svg width="10" height="10" aria-hidden="true"><rect width="10" height="10" rx="2" fill={holding.weight === 0 ? "var(--chart-zero)" : chartColor(index)} /></svg>{holding.ticker}</span><span className="tabular-nums">{pct(holding.weight, 2)}</span>
    </li>)}</ul>
  </div>;
}

export function AssetMixChart({ mix }: { mix: Record<string, number> }) {
  const entries = Object.entries(mix);
  const data = [Object.fromEntries(entries.map(([, weight], index) => [`mix${index}`, weight]))];
  const config = Object.fromEntries(entries.map(([label], index) => [`mix${index}`, { label, color: chartColor(index) }]));
  return <>
    <ChartContainer aria-label="Asset-class mix stacked bar chart" config={config} className="mt-3 h-8 w-full aspect-auto">
      <BarChart data={data} layout="vertical" margin={{ top: 0, bottom: 0, left: 0, right: 0 }} accessibilityLayer>
        <XAxis type="number" hide /><YAxis type="category" hide />
        {entries.map(([label], index) => <Bar key={label} dataKey={`mix${index}`} name={label} stackId="mix" fill={chartColor(index)} isAnimationActive={false} />)}
        <ChartTooltip cursor={false} content={<ChartTooltipContent hideLabel formatter={(value, name) => <span>{String(name)} · {pct(Number(value), 2)}</span>} />} />
      </BarChart>
    </ChartContainer>
    <dl className="mt-3 grid grid-cols-1 gap-x-5 gap-y-2 text-sm sm:grid-cols-2">{entries.map(([label, weight], index) => <div key={label} className="flex items-center justify-between gap-3"><dt className="flex items-center gap-2 text-muted-foreground"><svg width="10" height="10" aria-hidden="true"><rect width="10" height="10" rx="2" fill={chartColor(index)} /></svg>{label}</dt><dd className="tabular-nums">{pct(weight, 2)}</dd></div>)}</dl>
  </>;
}

export function OutcomesChart({ points }: { points: FanChartPoint[] }) {
  const data = fanChartData(points);
  return <>
    <ChartContainer aria-label="Normal-model outcome fan chart in CAD" config={{ outer: { label: "5th–95th percentile", color: "var(--chart-2)" }, inner: { label: "25th–75th percentile", color: "var(--chart-2)" }, p50: { label: "Median", color: "var(--primary)" } }} className="mt-5 h-72 w-full aspect-auto">
      <ComposedChart data={data} margin={{ top: 12, right: 8, bottom: 20, left: 0 }} accessibilityLayer>
        <CartesianGrid vertical={false} stroke="var(--border)" />
        <XAxis dataKey="year" type="number" domain={["dataMin", "dataMax"]} allowDecimals={false} tickLine={false} axisLine={false} label={{ value: "Year", position: "insideBottom", offset: -14, fill: "var(--muted-foreground)" }} />
        <YAxis tickFormatter={(value: number) => cad(value)} width={80} tickLine={false} axisLine={false} />
        <Area type="linear" dataKey="outer" fill="var(--chart-2)" fillOpacity={0.15} stroke="none" isAnimationActive={false} />
        <Area type="linear" dataKey="inner" fill="var(--chart-2)" fillOpacity={0.35} stroke="none" isAnimationActive={false} />
        <Line type="linear" dataKey="p50" stroke="var(--primary)" strokeWidth={2} dot={data.length === 1} isAnimationActive={false} />
        <ChartTooltip content={<ChartTooltipContent labelFormatter={(_label, payload) => {
          const point = payload?.[0]?.payload as { year?: number } | undefined;
          return point?.year === undefined ? "Outcomes" : `Year ${point.year}`;
        }} formatter={(value, name) => {
          const label = name === "outer" ? "5th–95th percentile" : name === "inner" ? "25th–75th percentile" : "Median";
          return <div className="flex flex-wrap justify-between gap-3"><span className="text-muted-foreground">{label}</span><span className="font-medium tabular-nums">{Array.isArray(value) ? value.map((endpoint) => cad(Number(endpoint))).join(" – ") : cad(Number(value))}</span></div>;
        }} />} />
      </ComposedChart>
    </ChartContainer>
    <div className="mt-2 flex flex-wrap justify-center gap-x-5 gap-y-2 text-xs text-muted-foreground"><span className="flex items-center gap-2"><span className="h-2 w-5 bg-chart-2/15" />5th–95th percentile</span><span className="flex items-center gap-2"><span className="h-2 w-5 bg-chart-2/35" />25th–75th percentile</span><span className="flex items-center gap-2"><span className="h-0.5 w-5 bg-primary" />Median</span></div>
  </>;
}