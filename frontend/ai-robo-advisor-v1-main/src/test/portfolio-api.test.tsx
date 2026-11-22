import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, pct, type Etf, type Portfolio, type RiskLevel } from "@/lib/api";
import { usePortfolio } from "@/hooks/use-portfolio";
import { portfolioRequest } from "@/lib/portfolio-settings";

const api = vi.hoisted(() => ({ getHealth: vi.fn(), getRiskLevels: vi.fn(), listEtfs: vi.fn(), optimize: vi.fn() }));
vi.mock("@/lib/api", async (original) => ({ ...await original<typeof import("@/lib/api")>(), ...api }));

const selected = ["XIU.TO", "VFV.TO", "XEF.TO", "XEC.TO", "XBB.TO", "XRE.TO", "CGL.TO"];
const funds = [...selected, "NEW.TO"].map((ticker) => ({ ticker, name: `API fund ${ticker}`, asset_class: "API asset class", expense_ratio: 0.00123 })) as Etf[];
const risks = [
  { key: "high", label: "Cautious", description: "API cautious description", risk_aversion: 12.7 },
  { key: "mid", label: "Balanced", description: "API balanced description", risk_aversion: 6.9 },
  { key: "low", label: "Adventurous", description: "API adventurous description", risk_aversion: 2.8 },
] as RiskLevel[];
const portfolio = { weights: { "NEW.TO": 0.7132 }, metrics: { expected_return: 0.08765 } } as unknown as Portfolio;
async function flush() { await act(async () => { await Promise.resolve(); await Promise.resolve(); }); }
async function advance(ms: number) { await act(async () => { await vi.advanceTimersByTimeAsync(ms); }); }

beforeEach(() => {
  vi.useFakeTimers();
  api.getHealth.mockResolvedValue({ status: "ok", funds: funds.length, eligible_funds: funds.length, data_as_of: "2026-11-20" });
  api.getRiskLevels.mockResolvedValue(risks);
  api.listEtfs.mockResolvedValue({ count: funds.length, etfs: funds });
  api.optimize.mockResolvedValue(portfolio);
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.resetAllMocks(); });

describe("Robo-Kit portfolio integration", () => {
  it("calls health on open and remains pending until the API succeeds", async () => {
    let resolve: ((data: object) => void) | undefined;
    api.getHealth.mockImplementation(() => new Promise((done) => { resolve = done; }));
    const { result } = renderHook(usePortfolio);
    expect(api.getHealth).toHaveBeenCalledTimes(1);
    expect(result.current.waking).toBe(true);
    await act(async () => { resolve?.({ status: "ok", funds: 8, eligible_funds: 8, data_as_of: "2026-11-20" }); });
    expect(result.current.waking).toBe(false);
    expect(result.current.health?.funds).toBe(8);
  });
  it("preselects exactly the seven requested API tickers and defaults to CAD 10000 and 10 years after 500 ms", async () => {
    const { result } = renderHook(usePortfolio);
    await flush();
    expect(result.current.tickers).toEqual(selected);
    await advance(499);
    expect(api.optimize).not.toHaveBeenCalled();
    await advance(1);
    expect(api.optimize).toHaveBeenCalledWith({ tickers: selected, risk_level: "balanced", amount: 10000, years: 10 }, expect.objectContaining({ signal: expect.any(AbortSignal) }));
  });
  it("uses API metadata, risk levels and returned weights without local replacements", async () => {
    const { result } = renderHook(usePortfolio);
    await flush(); await advance(500);
    expect(result.current.catalogue).toBe(funds);
    expect(result.current.assetClasses).toEqual(["API asset class"]);
    expect(result.current.riskLevels).toBe(risks);
    expect(result.current.result).toBe(portfolio);
    expect(result.current.result?.weights["NEW.TO"]).toBe(0.7132);
    expect(result.current.result?.metrics.expected_return).toBe(0.08765);
  });
  it("passes search and asset_classes to listEtfs without removing hidden selections", async () => {
    const { result } = renderHook(usePortfolio);
    await flush(); await advance(500);
    act(() => { result.current.setSearch("Vanguard"); result.current.setAssetClass("API asset class"); });
    await advance(500);
    expect(api.listEtfs).toHaveBeenLastCalledWith({ search: "Vanguard", asset_classes: ["API asset class"] }, expect.objectContaining({ signal: expect.any(AbortSignal) }));
    expect(result.current.tickers).toEqual(selected);
    expect(api.optimize).toHaveBeenCalledTimes(1);
  });
  it.each(["Cautious", "Balanced", "Adventurous"] as const)("sends lower-case %s label rather than the API key", async (label) => {
    const { result } = renderHook(usePortfolio);
    await flush();
    act(() => result.current.setRiskLabel(label));
    await advance(500);
    expect(api.optimize.mock.calls.at(-1)?.[0].risk_level).toBe(label.toLowerCase());
  });
  it("debounces changes to selection, risk, amount and years into one request", async () => {
    const { result } = renderHook(usePortfolio);
    await flush(); await advance(500); api.optimize.mockClear();
    act(() => result.current.toggleTicker("NEW.TO")); await advance(200);
    act(() => result.current.setRiskLabel("Cautious")); await advance(200);
    act(() => result.current.setAmount("25000")); await advance(200);
    act(() => result.current.setYears("20")); await advance(499);
    expect(api.optimize).not.toHaveBeenCalled();
    expect(result.current.optimizing).toBe(true);
    expect(result.current.result).toBeNull();
    await advance(1);
    expect(api.optimize).toHaveBeenCalledTimes(1);
    expect(api.optimize.mock.calls[0]?.[0]).toEqual({ tickers: [...selected, "NEW.TO"], risk_level: "cautious", amount: 25000, years: 20 });
  });
  it("requires at least two distinct selected funds", () => {
    expect(portfolioRequest(["XIU.TO"], "Balanced", "10000", "10")).toBeNull();
    expect(portfolioRequest(["XIU.TO", "XIU.TO"], "Balanced", "10000", "10")).toBeNull();
    expect(portfolioRequest(["XIU.TO", "VFV.TO"], "Balanced", "10000", "10")?.tickers).toEqual(["XIU.TO", "VFV.TO"]);
  });
  it.each([1, 30])("allows a horizon of %s years", (years) => {
    expect(portfolioRequest(selected, "Balanced", "10000", String(years))?.years).toBe(years);
  });
  it.each([0, 31, 1.5])("rejects a horizon of %s years", (years) => {
    expect(portfolioRequest(selected, "Balanced", "10000", String(years))).toBeNull();
  });
  it("shows a safe ApiError message and clears unavailable results", async () => {
    api.optimize.mockRejectedValue(new ApiError("Choose a basket with more defensive funds.", 422, "optimization_failed"));
    const { result } = renderHook(usePortfolio);
    await flush(); await advance(500);
    expect(result.current.errors).toEqual(["Choose a basket with more defensive funds."]);
    expect(result.current.result).toBeNull();
    expect(result.current.optimizing).toBe(false);
  });
  it("ignores an older response after the input changes", async () => {
    let resolve: ((value: Portfolio) => void) | undefined;
    api.optimize.mockImplementationOnce(() => new Promise((done) => { resolve = done; }));
    const { result } = renderHook(usePortfolio);
    await flush(); await advance(500);
    act(() => result.current.setAmount("20000"));
    await act(async () => { resolve?.(portfolio); });
    expect(result.current.result).toBeNull();
    expect(result.current.optimizing).toBe(true);
    await advance(500);
    expect(api.optimize.mock.calls.at(-1)?.[0].amount).toBe(20000);
    expect(result.current.result).toBe(portfolio);
  });
  it("formats API expense ratios as percentages with two decimals", () => {
    expect(pct(0.00123, 2)).toBe("0.12%");
    expect(pct(0.0056, 2)).toBe("0.56%");
    expect(pct(null, 2)).toBe("–");
  });
});