import { describe, expect, it } from "vitest";
import type { Holding } from "@/lib/api";
import { fanChartData, orderedHoldings } from "@/lib/portfolio-presentation";

describe("API portfolio presentation", () => {
  it("places zero-weight funds after funded holdings without modifying API weights", () => {
    const holdings = [
      { ticker: "ZERO.TO", weight: 0 },
      { ticker: "SMALL.TO", weight: 0.0001 },
      { ticker: "LARGE.TO", weight: 0.9999 },
    ] as Holding[];
    const sorted = orderedHoldings(holdings);
    expect(sorted.map((holding) => holding.ticker)).toEqual(["LARGE.TO", "SMALL.TO", "ZERO.TO"]);
    expect(sorted.map((holding) => holding.weight)).toEqual([0.9999, 0.0001, 0]);
    expect(holdings[0]?.ticker).toBe("ZERO.TO");
  });
  it("preserves the API's p5–p95 and p25–p75 bands and p50 CAD values", () => {
    expect(fanChartData([{ year: 12, p5: 9123.45, p25: 12345.67, p50: 15678.9, p75: 18901.23, p95: 23456.78 }])).toEqual([
      { year: 12, outer: [9123.45, 23456.78], inner: [12345.67, 18901.23], p50: 15678.9 },
    ]);
  });
});