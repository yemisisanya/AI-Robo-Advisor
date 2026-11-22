import type { OptimizeRequest, RiskLevelLabel } from "@/lib/api";
import { toRiskLevelInput } from "@/lib/api";

// Only selection/input defaults live here; fund metadata and finance belong to the API.
export const DEFAULT_TICKERS = ["XIU.TO", "VFV.TO", "XEF.TO", "XEC.TO", "XBB.TO", "XRE.TO", "CGL.TO"];
export const DEFAULT_AMOUNT = 10000;
export const DEFAULT_YEARS = 10;
export const OPTIMIZE_DEBOUNCE_MS = 500;

export function portfolioRequest(tickers: string[], label: RiskLevelLabel | null, amount: string, years: string): OptimizeRequest | null {
  const value = Number(amount);
  const horizon = Number(years);
  const unique = [...new Set(tickers)];
  if (unique.length < 2 || !label || !Number.isFinite(value) || value <= 0 || !Number.isInteger(horizon) || horizon < 1 || horizon > 30) return null;
  return { tickers: unique, risk_level: toRiskLevelInput(label), amount: value, years: horizon };
}