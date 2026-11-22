import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, type Backtest, type RiskLevelLabel, type StrategyResult } from "@/lib/api";
import { useBacktest } from "@/hooks/use-backtest";
import { performanceChartData } from "@/lib/portfolio-presentation";

const api = vi.hoisted(() => ({ backtest: vi.fn() }));
vi.mock("@/lib/api", async (original) => ({ ...await original<typeof import("@/lib/api")>(), ...api }));
const response = { results: {}, caveat: "API caveat" } as Backtest;
async function advance(ms: number) { await act(async () => { await vi.advanceTimersByTimeAsync(ms); }); }
beforeEach(() => { vi.useFakeTimers(); api.backtest.mockResolvedValue(response); });
afterEach(() => { cleanup(); vi.useRealTimers(); vi.resetAllMocks(); });

describe("Past performance API integration", () => {
  it("requests exactly the current tickers and lower-case risk label after debounce", async () => {
    const tickers = ["XIU.TO", "VFV.TO"];
    const { result } = renderHook(() => useBacktest(tickers, "Balanced"));
    await advance(499); expect(api.backtest).not.toHaveBeenCalled();
    await advance(1);
    expect(api.backtest).toHaveBeenCalledWith({ tickers, risk_level: "balanced" }, expect.objectContaining({ signal: expect.any(AbortSignal) }));
    expect(result.current.result).toBe(response);
  });
  it("updates for new selections and risk levels and ignores the previous response", async () => {
    let resolve: ((data: Backtest) => void) | undefined;
    api.backtest.mockImplementationOnce(() => new Promise((done) => { resolve = done; }));
    const { result, rerender } = renderHook(({ tickers, risk }: { tickers: string[]; risk: RiskLevelLabel }) => useBacktest(tickers, risk), { initialProps: { tickers: ["XIU.TO", "VFV.TO"], risk: "Balanced" as RiskLevelLabel } });
    await advance(500);
    rerender({ tickers: ["XIU.TO", "XBB.TO"], risk: "Cautious" });
    await act(async () => { resolve?.({ ...response, caveat: "Old response" }); });
    expect(result.current.result).toBeNull();
    await advance(500);
    expect(api.backtest.mock.calls.at(-1)?.[0]).toEqual({ tickers: ["XIU.TO", "XBB.TO"], risk_level: "cautious" });
    expect(result.current.result?.caveat).toBe("API caveat");
  });
  it("does not request a backtest with fewer than two distinct funds", async () => {
    const tickers = ["XIU.TO", "XIU.TO"];
    const { result } = renderHook(() => useBacktest(tickers, "Balanced"));
    await advance(500);
    expect(api.backtest).not.toHaveBeenCalled();
    expect(result.current.valid).toBe(false);
  });
  it("returns a safe API error message and no stale result", async () => {
    api.backtest.mockRejectedValue(new ApiError("These funds do not share enough history.", 422, "not_enough_data"));
    const tickers = ["XIU.TO", "VFV.TO"];
    const { result } = renderHook(() => useBacktest(tickers, "Balanced"));
    await advance(500);
    expect(result.current.error).toBe("These funds do not share enough history.");
    expect(result.current.result).toBeNull();
    expect(result.current.pending).toBe(false);
  });
  it("keeps every named strategy and its original growth values without inventing missing months", () => {
    const results = {
      "API Strategy A": { annual_return: 0.1, annual_volatility: 0.2, sharpe_ratio: 0.3, max_drawdown: -0.1, total_return: 0.1, growth_of_10000: [{ month: "2026-02", value: 11123.45 }, { month: "2026-01", value: 10012.34 }] },
      "Another/API strategy": { annual_return: 0.05, annual_volatility: 0.1, sharpe_ratio: 0.2, max_drawdown: -0.2, total_return: -0.01, growth_of_10000: [{ month: "2026-02", value: 9876.54 }] },
    } satisfies Record<string, StrategyResult>;
    const chart = performanceChartData(results);
    expect(chart.series.map((series) => series.name)).toEqual(["API Strategy A", "Another/API strategy"]);
    expect(chart.points).toEqual([{ month: "2026-01", strategy0: 10012.34 }, { month: "2026-02", strategy0: 11123.45, strategy1: 9876.54 }]);
  });
});