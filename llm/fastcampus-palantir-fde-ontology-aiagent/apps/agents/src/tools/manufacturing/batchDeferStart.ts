import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const batch_defer_start = tool(
  "batch_defer_start",
  "Postpone a queued batch's planned start date.",
  {
    batchId: z.string().min(1).describe("Domain ID of the queued batch, such as B-2126."),
    newPlannedStart: z.string().datetime().describe("New planned start datetime in ISO 8601 format."),
  },
  async ({ batchId, newPlannedStart }) => {
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    let response: Response;
    try {
      response = await fetch(
        `${ontologyUrl}/api/objects/batch/${encodeURIComponent(batchId)}/actions/deferStart`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ newPlannedStart }),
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
