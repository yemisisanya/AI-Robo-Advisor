import { act, cleanup, render, renderHook, screen, waitFor } from "@testing-library/react";
import { ClientProfile } from "@/components/client-profile";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useAdvice } from "@/hooks/use-advice";
import { ApiError, questionNumber, type AdviseResponse, type Persona, type RiskQuestion } from "@/lib/api";

const api = vi.hoisted(() => ({ getRiskQuestions: vi.fn(), getPersonas: vi.fn(), advise: vi.fn() }));
vi.mock("@/lib/api", async (original) => ({ ...await original<typeof import("@/lib/api")>(), ...api }));
const questions: RiskQuestion[] = [{ id: "api-question", group: "capacity", text: "API question", why: "API reason", options: [{ value: "api-value", label: "API option" }] }];
const client: Persona = { key: "api-client", label: "API client", description: "API description", prefill: { "api-question": "api-value" }, filters: {}, extra_slots: [], always_ask: [] };
const next: AdviseResponse = { status: "needs_more_info", next_question: questions[0] as RiskQuestion, missing_fields: ["a", "b", "c", "d", "e", "f", "g", "h"], answers_so_far: {}, errors: [] };
beforeEach(() => { api.getRiskQuestions.mockResolvedValue(questions); api.getPersonas.mockResolvedValue([client]); api.advise.mockResolvedValue(next); });
afterEach(() => { cleanup(); vi.resetAllMocks(); });

describe("API client questionnaire", () => {
  it("accepts a client basket without suggested picks, as returned by the live API", async () => {
    const response = { status: "ok", risk_profile: { label: "Balanced", confirmation_text: "API confirmation", contradictions: [] }, selection: { source: "client", tickers: ["A.TO", "B.TO"] }, portfolio: { weights: { "A.TO": 0.7, "B.TO": 0.3 } }, disclaimer: "API disclaimer" } as unknown as AdviseResponse;
    api.advise.mockResolvedValue(response);
    const { result } = renderHook(() => useAdvice("10000", ["A.TO", "B.TO"], true));
    await act(async () => result.current.start());
    await waitFor(() => expect(result.current.response).toBe(response));
    expect(() => render(<ClientProfile profile={result.current} />)).not.toThrow();
    if (result.current.response?.status !== "ok") throw new Error("Expected client recommendation");
    expect(result.current.response.portfolio.weights).toEqual({ "A.TO": 0.7, "B.TO": 0.3 });
    expect(result.current.response.disclaimer).toBe("API disclaimer");
  });
  it("loads both API catalogues and calls advise at the start with empty answers and CAD 10000", async () => {
    const { result } = renderHook(() => useAdvice("10000", ["A.TO", "B.TO"], false));
    await waitFor(() => expect(result.current.metaPending).toBe(false));
    expect(result.current.questions).toBe(questions);
    expect(result.current.personas).toEqual([client]);
    expect(api.advise.mock.calls[0]?.[0]).toEqual({ answers: {}, persona: null, amount: 10000 });
    expect(result.current.response).toBe(next);
    expect(questionNumber(next)).toBe(1);
  });
  it("copies persona prefill, remembers the key and does not mutate API metadata", async () => {
    const { result } = renderHook(() => useAdvice("10000", [], false));
    await waitFor(() => expect(result.current.metaPending).toBe(false));
    act(() => result.current.start(client));
    await waitFor(() => expect(api.advise).toHaveBeenLastCalledWith({ answers: { "api-question": "api-value" }, persona: "api-client", amount: 10000 }, expect.anything()));
    expect(result.current.answers).not.toBe(client.prefill);
    await act(async () => result.current.back());
    expect(result.current.answers).toEqual({});
    expect(client.prefill).toEqual({ "api-question": "api-value" });
  });
  it("Skip starts with no persona or answers", async () => {
    const { result } = renderHook(() => useAdvice("10000", [], false));
    await waitFor(() => expect(result.current.pending).toBe(false));
    await act(async () => result.current.start());
    expect(result.current.answers).toEqual({});
    expect(result.current.persona).toBeNull();
    expect(result.current.choosingPersona).toBe(false);
  });
  it("sends every option value and Back removes only the last answer", async () => {
    const { result } = renderHook(() => useAdvice("10000", [], false));
    await waitFor(() => expect(result.current.pending).toBe(false));
    act(() => result.current.answer("api-question", "api-value"));
    await waitFor(() => expect(api.advise.mock.calls.at(-1)?.[0].answers).toEqual({ "api-question": "api-value" }));
    act(() => result.current.answer("second", "other-value"));
    await waitFor(() => expect(api.advise.mock.calls.at(-1)?.[0].answers).toEqual({ "api-question": "api-value", second: "other-value" }));
    act(() => result.current.back());
    await waitFor(() => expect(api.advise.mock.calls.at(-1)?.[0].answers).toEqual({ "api-question": "api-value" }));
  });
  it("only sends client_adjustment more_cautious and confirmation does not override risk locally", async () => {
    const { result } = renderHook(() => useAdvice("10000", [], false));
    await waitFor(() => expect(result.current.pending).toBe(false));
    const calls = api.advise.mock.calls.length;
    act(() => result.current.confirm());
    expect(result.current.confirmed).toBe(true);
    expect(api.advise).toHaveBeenCalledTimes(calls);
    act(() => result.current.moreCautious());
    await waitFor(() => expect(api.advise.mock.calls.at(-1)?.[0].client_adjustment).toBe("more_cautious"));
  });
  it("sends ticked tickers only when own funds is enabled and updates the amount", async () => {
    const { result, rerender } = renderHook(({ own, amount, tickers }) => useAdvice(amount, tickers, own), { initialProps: { own: false, amount: "10000", tickers: ["A.TO", "B.TO"] } });
    await waitFor(() => expect(result.current.pending).toBe(false));
    expect(api.advise.mock.calls.at(-1)?.[0]).not.toHaveProperty("tickers");
    rerender({ own: true, amount: "20000", tickers: ["A.TO", "C.TO"] });
    await waitFor(() => expect(api.advise.mock.calls.at(-1)?.[0]).toEqual({ answers: {}, persona: null, amount: 20000, tickers: ["A.TO", "C.TO"] }));
    rerender({ own: false, amount: "20000", tickers: ["A.TO", "C.TO"] });
    await waitFor(() => expect(api.advise.mock.calls.at(-1)?.[0]).not.toHaveProperty("tickers"));
  });
  it("Start over clears answers, persona and cautious adjustment", async () => {
    const { result } = renderHook(() => useAdvice("10000", [], false));
    await waitFor(() => expect(result.current.metaPending).toBe(false));
    act(() => result.current.start(client));
    await waitFor(() => expect(result.current.pending).toBe(false));
    act(() => result.current.moreCautious());
    await waitFor(() => expect(result.current.pending).toBe(false));
    act(() => result.current.startOver());
    await waitFor(() => expect(api.advise.mock.calls.at(-1)?.[0]).toEqual({ answers: {}, persona: null, amount: 10000 }));
    expect(result.current.choosingPersona).toBe(true);
  });
  it("hides the cautious option when the API profile is already Cautious but keeps Looks right", async () => {
    const cautious = { status: "ok", risk_profile: { label: "Cautious", confirmation_text: "API confirmation", contradictions: [] }, selection: { source: "api", tickers: ["A.TO", "B.TO"] }, portfolio: { weights: { "A.TO": 0.7, "B.TO": 0.3 } }, disclaimer: "API disclaimer" } as unknown as AdviseResponse;
    api.advise.mockResolvedValue(cautious);
    const { result } = renderHook(() => useAdvice("10000", [], false));
    await waitFor(() => expect(result.current.metaPending).toBe(false));
    act(() => result.current.start());
    await waitFor(() => expect(result.current.response).toBe(cautious));
    expect(result.current.choosingPersona).toBe(false);
    render(<ClientProfile profile={result.current} />);
    expect(screen.queryByRole("button", { name: /more cautious/i })).toBeNull();
    expect(screen.getByRole("button", { name: /looks right/i })).toBeTruthy();
  });
  it("keeps the cautious option for a Balanced API profile", async () => {
    const balanced = { status: "ok", risk_profile: { label: "Balanced", confirmation_text: "API confirmation", contradictions: [] }, selection: { source: "api", tickers: ["A.TO", "B.TO"] }, portfolio: { weights: { "A.TO": 0.7, "B.TO": 0.3 } }, disclaimer: "API disclaimer" } as unknown as AdviseResponse;
    api.advise.mockResolvedValue(balanced);
    const { result } = renderHook(() => useAdvice("10000", [], false));
    await waitFor(() => expect(result.current.metaPending).toBe(false));
    act(() => result.current.start());
    await waitFor(() => expect(result.current.response).toBe(balanced));
    expect(result.current.choosingPersona).toBe(false);
    render(<ClientProfile profile={result.current} />);
    expect(screen.getByRole("button", { name: /more cautious/i })).toBeTruthy();
    expect(screen.getByRole("button", { name: /looks right/i })).toBeTruthy();
  });
  it("ignores cancelled older advice and shows safe API errors", async () => {
    let resolve: ((data: AdviseResponse) => void) | undefined;
    api.advise.mockImplementationOnce(() => new Promise((done) => { resolve = done; }));
    const { result } = renderHook(() => useAdvice("10000", [], false));
    api.advise.mockRejectedValue(new ApiError("Please check your answers.", 422, "invalid_request"));
    act(() => result.current.answer("api-question", "api-value"));
    await waitFor(() => expect(result.current.pending).toBe(false));
    await act(async () => { resolve?.(next); });
    expect(result.current.response).toBeNull();
    expect(result.current.errors).toEqual(["Please check your answers."]);
  });
  it("requires at least 2 own funds but permits an empty selection for API suggestions", async () => {
    const { result, rerender } = renderHook(({ own }) => useAdvice("10000", ["A.TO"], own), { initialProps: { own: true } });
    expect(result.current.valid).toBe(false);
    expect(api.advise).not.toHaveBeenCalled();
    rerender({ own: false });
    await waitFor(() => expect(result.current.pending).toBe(false));
    expect(api.advise).toHaveBeenCalledTimes(1);
  });
});