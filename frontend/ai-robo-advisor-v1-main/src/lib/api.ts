/**
 * Robo-Kit API client (Yemi's FastAPI service).
 *
 * The API does all the finance: questionnaire scoring, fund choice, optimization, simulation.
 * The app only shows what comes back. Never calculate or hard-code numbers in the app.
 *
 * - Values are decimals (0.0639 = 6.4%). Use pct() and cad() below to format them.
 * - Tickers are returned like "XIC.TO"; "XIC", "xic" and "XIC CN" are accepted.
 * - The free Render server sleeps after 15 idle minutes and takes up to a minute to wake,
 *   so call getHealth() when the app opens and show a loading state.
 * - Every error is thrown as ApiError with a plain-English message that is safe to show.
 */

// ---------------------------------------------------------------------------------------------
// Config
// ---------------------------------------------------------------------------------------------

const env = (import.meta as unknown as { env?: Record<string, string | undefined> }).env ?? {};

/** Base URL of the API. Override with VITE_API_BASE_URL; otherwise the live Render service. */
export const API_BASE_URL: string = (env.VITE_API_BASE_URL || "https://robo-kit-api.onrender.com").replace(/\/+$/, "");

/** Long enough for a sleeping free-tier server to wake up. */
const TIMEOUT_MS = 75_000;

/** Shown in the app as the API's own wording. */
export const DISCLAIMER = "Educational prototype, not personal financial advice.";

// ---------------------------------------------------------------------------------------------
// Errors
// ---------------------------------------------------------------------------------------------

export class ApiError extends Error {
  /** HTTP status, or 0 when the server could not be reached. */
  status: number;
  /** Machine-readable code from the API, e.g. "invalid_basket", or "network" / "timeout". */
  code: string;
  constructor(message: string, status: number, code: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function messageFromBody(body: unknown, status: number): { message: string; code: string } {
  const detail = (body as { detail?: unknown } | null)?.detail;
  // Standard API error: {"detail": {"error": "...", "message": "..."}}
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const d = detail as { error?: string; message?: string };
    if (d.message) return { message: d.message, code: d.error ?? "error" };
  }
  // FastAPI validation error: {"detail": [{loc, msg, type}]}
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { loc?: unknown[]; msg?: string };
    const field = Array.isArray(first.loc) ? first.loc.filter((x) => x !== "body").join(".") : "";
    return { message: `Invalid value${field ? ` for ${field}` : ""}: ${first.msg ?? "check the input"}.`, code: "invalid_request" };
  }
  if (status === 401) return { message: "The optimizer service needs an API key.", code: "unauthorized" };
  return { message: `The optimizer service returned an error (HTTP ${status}).`, code: "http_error" };
}

// ---------------------------------------------------------------------------------------------
// Request helper
// ---------------------------------------------------------------------------------------------

type QueryValue = string | number | boolean | string[] | null | undefined;

function buildUrl(path: string, query?: Record<string, QueryValue>): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value === undefined || value === null || value === "") continue;
    if (Array.isArray(value)) value.forEach((v) => params.append(key, v)); // FastAPI wants repeated keys
    else params.append(key, String(value));
  }
  const qs = params.toString();
  return `${API_BASE_URL}${path}${qs ? `?${qs}` : ""}`;
}

/** Drop undefined fields so the API applies its own defaults. */
function clean<T extends object>(body: T): Partial<T> {
  return Object.fromEntries(Object.entries(body).filter(([, v]) => v !== undefined)) as Partial<T>;
}

async function request<T>(method: "GET" | "POST", path: string, opts: { query?: Record<string, QueryValue>; body?: object; signal?: AbortSignal } = {}): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  const onAbort = () => controller.abort();
  opts.signal?.addEventListener("abort", onAbort);

  let res: Response;
  try {
    res = await fetch(buildUrl(path, opts.query), {
      method,
      headers: opts.body ? { "Content-Type": "application/json", Accept: "application/json" } : { Accept: "application/json" },
      body: opts.body ? JSON.stringify(clean(opts.body)) : undefined,
      signal: controller.signal,
    });
  } catch (err) {
    if (opts.signal?.aborted) throw err; // the caller cancelled; let them ignore it
    if (controller.signal.aborted) {
      throw new ApiError("The optimizer service took too long to respond. Please try again in a moment.", 0, "timeout");
    }
    throw new ApiError("Could not reach the optimizer service. Check your connection and try again.", 0, "network");
  } finally {
    clearTimeout(timer);
    opts.signal?.removeEventListener("abort", onAbort);
  }

  let body: unknown = null;
  const text = await res.text();
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = null;
    }
  }
  if (!res.ok) {
    const { message, code } = messageFromBody(body, res.status);
    throw new ApiError(message, res.status, code);
  }
  if (body === null) throw new ApiError("The optimizer service sent an empty or unreadable reply.", res.status, "bad_response");
  return body as T;
}

// ---------------------------------------------------------------------------------------------
// Types: shared
// ---------------------------------------------------------------------------------------------

/** Accepted by every endpoint that takes a risk level. */
export type RiskLevelInput = "cautious" | "balanced" | "adventurous" | "high" | "mid" | "low";
/** `key` names the risk aversion: high = Cautious, mid = Balanced, low = Adventurous. */
export type RiskLevelKey = "high" | "mid" | "low";
export type RiskLevelLabel = "Cautious" | "Balanced" | "Adventurous";
export type Scenario = "long_run" | "historical";

/** Client preferences that narrow the funds. Every field is optional. */
export interface FundFilters {
  asset_classes?: string[] | null; // e.g. ["Equity", "Fixed Income"]
  regions?: string[] | null; // keep only these, e.g. ["Canada", "US"]
  exclude_regions?: string[] | null;
  cad_only?: boolean; // only funds that trade in CAD
  hedged?: boolean | null; // true = hedged only, false = unhedged only
  esg_only?: boolean;
  esg_preferred?: boolean; // rank ESG funds first (not available on GET /etfs)
  exclude_sector_theme?: boolean;
  exclude_sectors?: string[] | null;
  max_fee?: number | null; // decimal, 0.0025 = 0.25%
  passive_only?: boolean;
  exclude_crypto?: boolean;
  search?: string | null; // matched against ticker and name
}

// ---------------------------------------------------------------------------------------------
// Types: meta
// ---------------------------------------------------------------------------------------------

export interface Health {
  status: "ok";
  funds: number;
  eligible_funds: number;
  data_as_of: string;
}

export interface Assumptions {
  expected_returns: string;
  market_proxy: string;
  risk_free_source: string;
  risk_free_basis: string;
  risk_free_rate: number;
  risk_free_average_over_data: number;
  scenarios: Record<Scenario, { label: string; market_premium: number }>;
  default_scenario: Scenario;
  history_blend: number;
  covariance: string;
  min_common_months: number;
  lookalike_correlation: number;
  data_as_of: string;
}

// ---------------------------------------------------------------------------------------------
// Types: profiles and questionnaire
// ---------------------------------------------------------------------------------------------

export interface RiskLevel {
  key: RiskLevelKey;
  label: RiskLevelLabel;
  description: string;
  risk_aversion: number; // lambda
  target_equity: number;
  equity_min: number;
  equity_max: number;
  min_defensive: number; // minimum bonds + cash
  max_weight: number; // cap per fund
  max_sector_theme: number;
  max_commodity: number;
  max_real_estate: number;
  max_cash: number;
  slots: string[];
}

export interface Persona {
  key: string;
  label: string;
  description: string;
  prefill: Record<string, string>;
  filters: FundFilters;
  extra_slots: string[];
  always_ask: string[];
}

export interface QuestionOption {
  value: string; // send this back
  label: string; // show this
}

export interface RiskQuestion {
  id: string;
  group: "capacity" | "willingness";
  text: string;
  why: string;
  options: QuestionOption[];
}

/** Question id -> option value. */
export type Answers = Record<string, string>;

export interface RiskProfile {
  complete: boolean;
  answers: Answers;
  missing_fields: string[];
  next_question: RiskQuestion | null;
  level: RiskLevelKey | null;
  label: RiskLevelLabel | null;
  capacity_score: number | null; // internal, don't show clients
  willingness_score: number | null; // internal, don't show clients
  capacity_level: RiskLevelKey | null;
  willingness_level: RiskLevelKey | null;
  overrides: string[];
  contradictions: string[];
  confirmation_text: string | null;
  errors: unknown[]; // invalid answers, dropped and asked again
}

// ---------------------------------------------------------------------------------------------
// Types: selection
// ---------------------------------------------------------------------------------------------

export interface Etf {
  ticker: string;
  name: string;
  issuer: string;
  asset_class: string;
  asset_subclass: string;
  region: string;
  sector_focus: string;
  theme_tags: string;
  strategy_tags: string;
  management_style: string;
  trading_ccy: string;
  hedge_policy: string;
  expense_ratio: number | null;
  expense_ratio_basis: string;
  aum_usd_m: number | null;
  yield_12m: number | null;
  vol_ann: number | null;
  vol_bucket: string;
  n_months: number;
  top_sector: string | null;
  stock_share: number | null;
  optimizer_eligible: string;
  eligibility_reason: string;
  equity_exposure: number | null;
  lookalike_group: string | null;
  data_warnings: string[];
}

export interface EtfList {
  count: number;
  etfs: Etf[];
}

export interface BuildingBlock {
  key: string;
  label: string;
}

export interface Pick {
  slot: string;
  slot_label: string;
  ticker: string;
  name: string;
  expense_ratio: number | null;
  reason: string;
}

export interface Suggestion {
  tickers: string[];
  picks: Pick[];
  skipped_slots: unknown[];
  candidates_considered: number;
}

// ---------------------------------------------------------------------------------------------
// Types: portfolio
// ---------------------------------------------------------------------------------------------

export interface Holding {
  ticker: string;
  name: string;
  asset_class: string;
  weight: number;
  amount: number;
  expected_return: number;
  volatility: number;
  beta: number; // internal
  risk_contribution: number;
  expense_ratio: number | null;
}

export interface Metrics {
  expected_return: number;
  volatility: number;
  sharpe_ratio: number; // internal
  equity_share: number;
  bonds_and_cash_share: number;
  weighted_fee: number;
  bad_year_return: number;
}

export interface DataInfo {
  months_used: number;
  window_start: string;
  window_end: string;
  risk_free_rate: number;
  risk_free_source: string;
  scenario: Scenario;
  scenario_label: string;
  market_premium: number;
  data_as_of: string;
}

export interface Percentiles {
  p5: number;
  p25: number;
  p50: number;
  p75: number;
  p95: number;
}

export interface FanChartPoint extends Percentiles {
  year: number;
}

export interface OutcomeModel {
  one_year_return: Percentiles;
  chance_of_loss_one_year: number;
  chance_below_start_at_horizon: number;
  fan_chart: FanChartPoint[]; // dollar values, one row per year
  horizon_years: number;
}

export interface Outcomes {
  amount: number;
  headline_model: "normal" | "historical";
  headline: {
    typical_range_one_year: [number, number];
    bad_year_value: number;
    chance_of_loss_one_year: number;
    text: string; // show this sentence to the client
  };
  models: { normal: OutcomeModel; historical: OutcomeModel };
  paths: number;
}

export interface Portfolio {
  risk_level: { key: RiskLevelKey; label: RiskLevelLabel; risk_aversion: number };
  weights: Record<string, number>;
  holdings: Holding[];
  asset_class_mix: Record<string, number>;
  metrics: Metrics;
  explanation: string[];
  warnings: string[];
  removed_duplicates: { ticker: string; kept: string; reason: string }[];
  suggestions: string[];
  data: DataInfo;
  outcomes: Outcomes;
}

export interface StrategyResult {
  annual_return: number;
  annual_volatility: number;
  sharpe_ratio: number;
  max_drawdown: number;
  total_return: number;
  growth_of_10000: { month: string; value: number }[];
}

export interface Backtest {
  test_period: { start: string; end: string; months: number };
  train_months: number;
  rebalance_every_months: number;
  scenario: Scenario;
  risk_free_rate: number;
  /** Keyed by strategy name, e.g. "Optimizer", "60/40 (XIC, XAW, ZAG)", "VBAL (balanced fund)". */
  results: Record<string, StrategyResult>;
  rebalances: { as_of: string; weights: Record<string, number> }[];
  caveat: string; // always show it with the chart
}

export interface Frontier {
  points: { risk_aversion: number; expected_return: number; volatility: number }[];
  risk_levels: Record<string, { expected_return: number; volatility: number }>;
  funds: { ticker: string; expected_return: number; volatility: number }[];
}

export interface ScenarioResult {
  label: string;
  market_premium: number;
  weights: Record<string, number>;
  metrics: Metrics;
}

export interface Scenarios {
  risk_level: RiskLevelLabel;
  scenarios: Record<Scenario, ScenarioResult>;
  difference: { expected_return: number; equity_share: number };
  note: string;
}

// ---------------------------------------------------------------------------------------------
// Types: chat (/advise)
// ---------------------------------------------------------------------------------------------

export interface AdviseRequest {
  answers?: Answers;
  persona?: string | null;
  filters?: FundFilters | null;
  /** The client's own funds. Leave out to get a suggested basket. Send at least 2. */
  tickers?: string[] | null;
  client_adjustment?: "more_cautious" | null;
  /** Skip the questionnaire and use this level. */
  risk_level?: RiskLevelInput | null;
  years?: number | null; // 1 to 40; defaults from the horizon answer
  amount?: number; // CAD, default 10,000
  scenario?: Scenario | null;
}

export interface AdviseNeedsMoreInfo {
  status: "needs_more_info";
  missing_fields: string[];
  next_question: RiskQuestion;
  answers_so_far: Answers;
  errors: unknown[];
}

export interface AdviseSelection extends Suggestion {
  source: "suggested" | "client";
}

export interface AdviseOk {
  status: "ok";
  risk_profile: RiskProfile;
  selection: AdviseSelection;
  portfolio: Portfolio;
  disclaimer: string;
}

export type AdviseResponse = AdviseNeedsMoreInfo | AdviseOk;

// ---------------------------------------------------------------------------------------------
// Types: learn
// ---------------------------------------------------------------------------------------------

export interface LearnTopicSummary {
  id: string;
  title: string;
  summary: string;
}

export interface LearnTopic extends LearnTopicSummary {
  order: number;
  source: string;
  body: string; // Markdown
  live_examples: string[];
}

// ---------------------------------------------------------------------------------------------
// Endpoints
// ---------------------------------------------------------------------------------------------

type Opts = { signal?: AbortSignal };

// meta
export const getHealth = (o: Opts = {}) => request<Health>("GET", "/health", o);
export const getAssumptions = (o: Opts = {}) => request<Assumptions>("GET", "/assumptions", o);

// profiles and questionnaire
export const getRiskLevels = (o: Opts = {}) => request<RiskLevel[]>("GET", "/risk-levels", o);
export const getPersonas = (o: Opts = {}) => request<Persona[]>("GET", "/personas", o);
export const getRiskQuestions = (o: Opts = {}) => request<RiskQuestion[]>("GET", "/risk-questions", o);
export const getRiskProfile = (
  body: { answers?: Answers; persona?: string | null; client_adjustment?: "more_cautious" | null },
  o: Opts = {},
) => request<RiskProfile>("POST", "/risk-profile", { ...o, body });

// selection
export interface ListEtfsParams extends Omit<FundFilters, "esg_preferred"> {
  include_ineligible?: boolean; // also list catalogue-only funds such as leveraged ETFs
}
export const listEtfs = (params: ListEtfsParams = {}, o: Opts = {}) =>
  request<EtfList>("GET", "/etfs", { ...o, query: params as Record<string, QueryValue> });
export const getEtf = (ticker: string, o: Opts = {}) =>
  request<Etf>("GET", `/etfs/${encodeURIComponent(ticker)}`, o);
export const getBuildingBlocks = (o: Opts = {}) => request<BuildingBlock[]>("GET", "/building-blocks", o);
export const suggest = (
  body: { risk_level: RiskLevelInput; persona?: string | null; filters?: FundFilters | null },
  o: Opts = {},
) => request<Suggestion>("POST", "/suggest", { ...o, body });

// portfolio
export interface OptimizeRequest {
  tickers: string[]; // at least 2
  risk_level: RiskLevelInput;
  min_weights?: Record<string, number> | null; // funds the client insists on, e.g. {"XIU.TO": 0.05}
  years?: number; // 1 to 40, default 1
  amount?: number; // CAD, default 10,000
  drop_duplicates?: boolean; // default true
  scenario?: Scenario | null;
}
export const optimize = (body: OptimizeRequest, o: Opts = {}) =>
  request<Portfolio>("POST", "/optimize", { ...o, body });

export const simulate = (
  body: { weights: Record<string, number>; years?: number; amount?: number; scenario?: Scenario | null },
  o: Opts = {},
) => request<Outcomes>("POST", "/simulate", { ...o, body });

export const backtest = (
  body: { risk_level: RiskLevelInput; tickers?: string[] | null; persona?: string | null; filters?: FundFilters | null; scenario?: Scenario | null },
  o: Opts = {},
) => request<Backtest>("POST", "/backtest", { ...o, body });

export const frontier = (
  body: { tickers: string[]; risk_level?: RiskLevelInput; points?: number; scenario?: Scenario | null },
  o: Opts = {},
) => request<Frontier>("POST", "/frontier", { ...o, body });

export const compareScenarios = (
  body: { risk_level?: RiskLevelInput; tickers?: string[] | null; persona?: string | null; filters?: FundFilters | null; amount?: number },
  o: Opts = {},
) => request<Scenarios>("POST", "/scenarios", { ...o, body });

// chat
/** The main call: answers so far -> next question, or the full recommendation. */
export const advise = (body: AdviseRequest = {}, o: Opts = {}) =>
  request<AdviseResponse>("POST", "/advise", { ...o, body });

// learn
export const listLearnTopics = (o: Opts = {}) => request<LearnTopicSummary[]>("GET", "/learn", o);
export const getLearnTopic = (id: string, o: Opts = {}) =>
  request<LearnTopic>("GET", `/learn/${encodeURIComponent(id)}`, o);

// ---------------------------------------------------------------------------------------------
// Helpers for the UI
// ---------------------------------------------------------------------------------------------

/** "Balanced" -> "balanced", for sending a label back as risk_level. */
export const toRiskLevelInput = (label: RiskLevelLabel | string): RiskLevelInput =>
  label.toLowerCase() as RiskLevelInput;

/** 0.0639 -> "6.4%". Fees: pct(0.0006, 2) -> "0.06%". Null -> "–". */
export function pct(value: number | null | undefined, decimals = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return `${(value * 100).toFixed(decimals)}%`;
}

/** 3500 -> "$3,500". */
export function cad(value: number | null | undefined, decimals = 0): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return value.toLocaleString("en-CA", { style: "currency", currency: "CAD", minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

/** Question progress, e.g. "Question 3 of 8", from an advise() reply. */
export function questionNumber(r: AdviseNeedsMoreInfo, total = 8): number {
  return total - r.missing_fields.length + 1;
}
