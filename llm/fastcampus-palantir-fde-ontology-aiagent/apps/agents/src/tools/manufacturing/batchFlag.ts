import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const batch_flag = tool(
  "batch_flag",
  "Create an open operational flag for a batch without changing the batch's status.",
  {
    batchId: z.string().min(1).describe("Domain ID of the batch to flag."),
    reason: z.string().min(1).describe("Evidence-based description of the fermentation-health drift."),
    severity: z.enum(["low", "medium", "high"]).describe("Severity of the supported drift."),
  },
  async ({ batchId, reason, severity }) => {
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    let response: Response;
    try {
      response = await fetch(
        `${ontologyUrl}/api/objects/batch/${encodeURIComponent(batchId)}/actions/flag`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ reason, severity }),
        },
      );
    } catch (cause) {
      return {
        isError: true,
        content: [{ type: "text", text: `Could not reach the ontology API at ${ontologyUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }],
      };
    }

    const result = await response.json().catch(() => null) as { data?: unknown; error?: string } | null;
    if (!response.ok) {
      return {
        isError: true,
        content: [{ type: "text", text: result?.error ?? `Ontology API request failed (${response.status})` }],
      };
    }
    return { content: [{ type: "text", text: JSON.stringify(result?.data ?? result, null, 2) }] };
  },
);
