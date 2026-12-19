/**
 * Drop-in Vercel AI SDK tool for quote-verified PDF extraction via Regesto.
 *
 * Every extracted field is returned with a mechanically verified verbatim quote,
 * page number, and PDF bounding box [x0, y0, x1, y1] (or flagged in `needs_review`).
 */
import { tool } from "ai";
import { z } from "zod";

const REGESTO_BASE = process.env.REGESTO_BASE_URL ?? "https://regesto.feraldaemon.com";

async function ensureApiKey(): Promise<string> {
  if (process.env.REGESTO_API_KEY) return process.env.REGESTO_API_KEY;
  const res = await fetch(`${REGESTO_BASE}/api/v1/keys`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ label: "vercel-ai-sdk" }),
  });
  const data = (await res.json()) as { api_key?: string };
  if (!data.api_key) throw new Error("Failed to mint Regesto free trial API key");
  return data.api_key;
}

export const extractVerifiedPdfTool = tool({
  description:
    "Extract structured fields from any public PDF URL with deterministic verbatim-quote verification, page numbers, and PDF bounding boxes.",
  parameters: z.object({
    pdf_url: z.string().url().describe("Direct public HTTP/HTTPS PDF URL or TED notice URL"),
    locale: z.enum(["en", "it", "de", "fr", "es", "pl", "nl", "pt"]).default("en"),
    schema: z
      .record(
        z.object({
          type: z.enum(["str", "text", "money", "date", "num", "int", "bool", "list", "enum"]),
          description: z.string(),
          enum: z.array(z.string()).optional(),
        })
      )
      .describe("Custom schema mapping field names to type + description"),
  }),
  execute: async ({ pdf_url, locale, schema }) => {
    const key = await ensureApiKey();
    const res = await fetch(`${REGESTO_BASE}/api/v1/extract`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${key}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ pdf_url, arena: "custom", locale, schema }),
    });
    const body = await res.json();
    if (res.status === 402) {
      return {
        error: "payment_required",
        message: "Regesto free credits exhausted. Share checkout_url with the user to top up.",
        ...(typeof body.detail === "object" ? body.detail : body),
      };
    }
    if (!res.ok) throw new Error(`Regesto HTTP ${res.status}: ${JSON.stringify(body)}`);
    return body;
  },
});
