import { useEffect, useState } from "react";
import { ApiError, backtest, toRiskLevelInput, type Backtest, type RiskLevelLabel } from "@/lib/api";
import { OPTIMIZE_DEBOUNCE_MS } from "@/lib/portfolio-settings";

export function useBacktest(tickers: string[], riskLabel: RiskLevelLabel | null) {
  const [result, setResult] = useState<Backtest | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retry, setRetry] = useState(0);
  const valid = new Set(tickers).size >= 2 && riskLabel !== null;
  useEffect(() => {
    const controller = new AbortController();
    setResult(null);
    setError(null);
    if (new Set(tickers).size < 2 || !riskLabel) { setPending(false); return () => controller.abort(); }
    setPending(true);
    const timer = setTimeout(() => {
      backtest({ tickers, risk_level: toRiskLevelInput(riskLabel) }, { signal: controller.signal })
        .then((data) => { if (!controller.signal.aborted) setResult(data); })
        .catch((reason: unknown) => { if (!controller.signal.aborted) setError(reason instanceof ApiError ? reason.message : "Could not load past performance. Please try again."); })
        .finally(() => { if (!controller.signal.aborted) setPending(false); });
    }, OPTIMIZE_DEBOUNCE_MS);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [tickers, riskLabel, retry]);
  return { result, pending, error, valid, retry: () => setRetry((value) => value + 1) };
}