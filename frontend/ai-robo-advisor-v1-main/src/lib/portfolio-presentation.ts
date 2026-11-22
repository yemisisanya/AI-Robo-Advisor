import type { FanChartPoint, Holding, StrategyResult } from "@/lib/api";

export function orderedHoldings(holdings: Holding[]): Holding[] {
  return [...holdings].sort((a, b) => b.weight - a.weight);
}

// Recharts range areas accept pairs: preserve both endpoints supplied by the API.
export function fanChartData(points: FanChartPoint[]) {
  return points.map((point) => ({
    year: point.year,
    outer: [point.p5, point.p95],
    inner: [point.p25, point.p75],
    p50: point.p50,
  }));
}

export function performanceChartData(results: Record<string, StrategyResult>) {
  const series = Object.entries(results).map(([name, result], index) => ({ name, key: `strategy${index}`, result }));
  const months = new Map<string, { month: string; [key: string]: number | string }>();
  for (const strategy of series) {
    for (const point of strategy.result.growth_of_10000) {
      const row = months.get(point.month) ?? { month: point.month };
      row[strategy.key] = point.value;
      months.set(point.month, row);
    }
  }
  return { series, points: [...months.values()].sort((a, b) => a.month.localeCompare(b.month)) };
}