import { useEffect, useState } from "react";
import { advise, ApiError, getPersonas, getRiskQuestions, type AdviseResponse, type Answers, type Persona, type RiskQuestion } from "@/lib/api";

const message = (error: unknown) => error instanceof ApiError ? error.message : "Something went wrong. Please try again.";

export function useAdvice(amount: string, tickers: string[], ownFunds: boolean) {
  const [answers, setAnswers] = useState<Answers>({});
  const [persona, setPersona] = useState<string | null>(null);
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [questions, setQuestions] = useState<RiskQuestion[]>([]);
  const [history, setHistory] = useState<string[]>([]);
  const [choosingPersona, setChoosingPersona] = useState(true);
  const [adjustment, setAdjustment] = useState<"more_cautious" | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [response, setResponse] = useState<AdviseResponse | null>(null);
  const [pending, setPending] = useState(true);
  const [metaPending, setMetaPending] = useState(true);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const retry = () => setAttempt((value) => value + 1);

  useEffect(() => {
    const controller = new AbortController();
    setMetaPending(true);
    setMetaError(null);
    Promise.all([getPersonas({ signal: controller.signal }), getRiskQuestions({ signal: controller.signal })])
      .then(([clients, items]) => { if (!controller.signal.aborted) { setPersonas(clients); setQuestions(items); } })
      .catch((err: unknown) => { if (!controller.signal.aborted) setMetaError(message(err)); })
      .finally(() => { if (!controller.signal.aborted) setMetaPending(false); });
    return () => controller.abort();
  }, [attempt]);

  // Each answer goes straight to the API; no local scoring or questionnaire branching.
  const selectedTickers = ownFunds ? JSON.stringify(tickers) : null;
  const valid = Number.isFinite(Number(amount)) && Number(amount) > 0 && (!ownFunds || new Set(tickers).size >= 2);
  useEffect(() => {
    const controller = new AbortController();
    setResponse(null);
    setError(null);
    setConfirmed(false);
    if (!valid) { setPending(false); return () => controller.abort(); }
    setPending(true);
    advise({ answers, persona, amount: Number(amount), ...(selectedTickers ? { tickers: JSON.parse(selectedTickers) as string[] } : {}), ...(adjustment ? { client_adjustment: adjustment } : {}) }, { signal: controller.signal })
      .then((data) => { if (!controller.signal.aborted) setResponse(data); })
      .catch((err: unknown) => { if (!controller.signal.aborted) setError(message(err)); })
      .finally(() => { if (!controller.signal.aborted) setPending(false); });
    return () => controller.abort();
  }, [answers, persona, amount, selectedTickers, adjustment, valid, attempt]);

  const start = (client?: Persona) => {
    const prefill = { ...client?.prefill };
    setAnswers(prefill);
    setPersona(client?.key ?? null);
    setHistory(questions.filter((question) => question.id in prefill).map((question) => question.id));
    setAdjustment(null);
    setChoosingPersona(false);
  };
  const answer = (id: string, value: string) => {
    setAnswers((previous) => ({ ...previous, [id]: value }));
    setHistory((previous) => [...previous.filter((key) => key !== id), id]);
    setAdjustment(null);
  };
  const back = () => {
    const last = history.at(-1);
    if (!last) return;
    setAnswers((previous) => { const next = { ...previous }; delete next[last]; return next; });
    setHistory((previous) => previous.slice(0, -1));
    setAdjustment(null);
  };
  const startOver = () => {
    setAnswers({}); setPersona(null); setHistory([]); setAdjustment(null); setConfirmed(false); setChoosingPersona(true);
  };
  return { answers, persona, personas, questions, choosingPersona, response, pending, metaPending, errors: [metaError, error].filter((value): value is string => value !== null), valid, confirmed, confirm: () => setConfirmed(true), moreCautious: () => { setAdjustment("more_cautious"); retry(); }, canGoBack: history.length > 0, start, answer, back, startOver, retry };
}