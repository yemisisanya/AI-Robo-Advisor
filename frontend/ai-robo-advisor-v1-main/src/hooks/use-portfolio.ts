import { useEffect, useMemo, useState } from "react";
import { ApiError, getHealth, getRiskLevels, listEtfs, optimize, type Etf, type Health, type Portfolio, type RiskLevel, type RiskLevelLabel } from "@/lib/api";
import { DEFAULT_AMOUNT, DEFAULT_TICKERS, DEFAULT_YEARS, OPTIMIZE_DEBOUNCE_MS, portfolioRequest } from "@/lib/portfolio-settings";

const errorMessage = (error: unknown) => error instanceof ApiError ? error.message : "Something went wrong. Please try again.";

export function usePortfolio({ optimizeEnabled = true }: { optimizeEnabled?: boolean } = {}) {
  const [health, setHealth] = useState<Health | null>(null);
  const [waking, setWaking] = useState(true);
  const [funds, setFunds] = useState<Etf[]>([]);
  const [catalogue, setCatalogue] = useState<Etf[]>([]);
  const [fundsLoading, setFundsLoading] = useState(true);
  const [riskLevels, setRiskLevels] = useState<RiskLevel[]>([]);
  const [riskLabel, setRiskLabel] = useState<RiskLevelLabel | null>(null);
  const [tickers, setTickers] = useState<string[]>([]);
  const [amount, setAmount] = useState(String(DEFAULT_AMOUNT));
  const [years, setYears] = useState(String(DEFAULT_YEARS));
  const [search, setSearch] = useState("");
  const [assetClass, setAssetClass] = useState("all");
  const [result, setResult] = useState<Portfolio | null>(null);
  const [optimizing, setOptimizing] = useState(false);
  const [errors, setErrors] = useState<Record<string, string | null>>({});
  const [retry, setRetry] = useState(0);
  const setError = (key: string, value: string | null) => setErrors((previous) => ({ ...previous, [key]: value }));

  // Start in the browser, not a blocking SSR loader, so the wake-up banner is visible immediately.
  useEffect(() => {
    const controller = new AbortController();
    const options = { signal: controller.signal };
    setWaking(true);
    setHealth(null);
    setError("health", null);
    setError("catalogue", null);
    setError("risk", null);
    getHealth(options).then((data) => { if (!controller.signal.aborted) setHealth(data); })
      .catch((error: unknown) => { if (!controller.signal.aborted) setError("health", errorMessage(error)); })
      .finally(() => { if (!controller.signal.aborted) setWaking(false); });
    listEtfs({}, options).then((data) => {
      if (controller.signal.aborted) return;
      setCatalogue(data.etfs);
      setTickers((previous) => previous.length ? previous : DEFAULT_TICKERS.filter((ticker) => data.etfs.some((fund) => fund.ticker === ticker)));
    }).catch((error: unknown) => { if (!controller.signal.aborted) setError("catalogue", errorMessage(error)); });
    getRiskLevels(options).then((data) => {
      if (controller.signal.aborted) return;
      setRiskLevels(data);
      setRiskLabel((previous) => data.some((level) => level.label === previous) ? previous : (data.find((level) => level.label.toLowerCase() === "balanced") ?? data[0])?.label ?? null);
    }).catch((error: unknown) => { if (!controller.signal.aborted) setError("risk", errorMessage(error)); });
    return () => controller.abort();
  }, [retry]);

  useEffect(() => {
    const controller = new AbortController();
    setFundsLoading(true);
    setError("funds", null);
    const timer = setTimeout(() => {
      listEtfs({ search, asset_classes: assetClass === "all" ? [] : [assetClass] }, { signal: controller.signal })
        .then((data) => { if (!controller.signal.aborted) setFunds(data.etfs); })
        .catch((error: unknown) => { if (!controller.signal.aborted) { setFunds([]); setError("funds", errorMessage(error)); } })
        .finally(() => { if (!controller.signal.aborted) setFundsLoading(false); });
    }, search || assetClass !== "all" ? OPTIMIZE_DEBOUNCE_MS : 0);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [search, assetClass, retry]);

  const request = useMemo(() => portfolioRequest(tickers, riskLabel, amount, years), [tickers, riskLabel, amount, years]);
  useEffect(() => {
    const controller = new AbortController();
    setResult(null);
    setError("optimize", null);
    if (!request || !optimizeEnabled) { setOptimizing(false); return () => controller.abort(); }
    setOptimizing(true);
    const timer = setTimeout(() => {
      optimize(request, { signal: controller.signal })
        .then((data) => { if (!controller.signal.aborted) setResult(data); })
        .catch((error: unknown) => { if (!controller.signal.aborted) setError("optimize", errorMessage(error)); })
        .finally(() => { if (!controller.signal.aborted) setOptimizing(false); });
    }, OPTIMIZE_DEBOUNCE_MS);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [request, retry, optimizeEnabled]);

  const toggleTicker = (ticker: string) => setTickers((previous) => previous.includes(ticker) ? previous.filter((value) => value !== ticker) : [...previous, ticker]);
  const assetClasses = useMemo(() => [...new Set(catalogue.map((fund) => fund.asset_class))].sort(), [catalogue]);
  return { health, waking, funds, catalogue, fundsLoading, riskLevels, riskLabel, setRiskLabel, tickers, toggleTicker, amount, setAmount, years, setYears, search, setSearch, assetClass, setAssetClass, assetClasses, result, optimizing, request, errors: Object.values(errors).filter((value): value is string => value !== null), retry: () => setRetry((previous) => previous + 1) };
}