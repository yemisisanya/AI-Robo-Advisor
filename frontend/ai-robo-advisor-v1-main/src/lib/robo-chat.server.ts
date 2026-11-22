// Server-only: Deco-Robo chat handler. Keeps the model, prompt, tools and
// LOVABLE_API_KEY on the server; the browser only sends UIMessage history.

import { createOpenAI } from "@ai-sdk/openai";
import { convertToModelMessages, stepCountIs, streamText, tool, type UIMessage } from "ai";
import { z } from "zod";

import {
  createLovableAiGatewayRunIdFetch,
  getLovableAiGatewayRunId,
  withLovableAiGatewayRunIdHeader,
} from "./ai-gateway.server";

const GATEWAY_URL = "https://ai.gateway.lovable.dev/v1";
const MODEL = "openai/gpt-6-astra";

const SYSTEM_PROMPT = `You are Deco-Robo, a plain-spoken educational guide for Canadian ETF investors.
Answer general ETF questions in simple language and Canadian spelling. Never promise returns.
The team's Robo-Kit API is the sole source of ETF data, risk levels, questionnaire scoring and portfolio weights.
Do not invent or calculate financial figures, risk scores, risk thresholds, fund lists, prices or allocations.
If API results are provided, explain only the funds, labels and figures in those results.
If they are not provided, direct the investor to the portfolio builder for current API data and results.
Do not treat an older message or a former local dataset as a current source of financial data.
When asking a general question, you may call suggest_replies with short suggested answers.`;

const suggestRepliesTool = tool({
  description:
    "Offer 3-4 short quick-reply suggestions the user can tap instead of typing. Call this whenever you ask a question or offer choices.",
  inputSchema: z.object({
    suggestions: z.array(z.string()).describe("3-4 short suggested replies, each under 6 words"),
  }),
  execute: async ({ suggestions }) => ({ suggestions }),
});

export async function handleRoboChat(request: Request): Promise<Response> {
  const apiKey = process.env["LOVABLE_API_KEY"];
  if (!apiKey) {
    return Response.json({ error: "The AI service is not configured yet." }, { status: 500 });
  }

  let messages: UIMessage[];
  try {
    const body = (await request.json()) as { messages?: UIMessage[] };
    if (!Array.isArray(body.messages)) throw new Error("missing messages");
    messages = body.messages;
  } catch {
    return Response.json({ error: "Invalid chat request." }, { status: 400 });
  }

  const runIdFetch = createLovableAiGatewayRunIdFetch(getLovableAiGatewayRunId(request));
  const provider = createOpenAI({
    baseURL: GATEWAY_URL,
    apiKey,
    headers: { "Lovable-API-Key": apiKey, "X-Lovable-AIG-SDK": "vercel-ai-sdk" },
    fetch: runIdFetch.fetch,
  });

  const result = streamText({
    model: provider.responses(MODEL),
    system: SYSTEM_PROMPT,
    messages: await convertToModelMessages(messages),
    tools: { suggest_replies: suggestRepliesTool },
    stopWhen: stepCountIs(5),
    abortSignal: request.signal,
    providerOptions: {
      openai: {
        store: false,
        forceReasoning: true,
        reasoningEffort: "low",
        reasoningSummary: "auto",
        include: ["reasoning.encrypted_content"],
      },
    },
  });

  return withLovableAiGatewayRunIdHeader(
    result.toUIMessageStreamResponse({ originalMessages: messages }),
    runIdFetch,
  );
}
