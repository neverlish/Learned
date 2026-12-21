import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const batch_place_on_hold = tool(
  "batch_place_on_hold",
  "Place a fermenting or conditioning batch on hold for a confirmed contamination or safety stop, recording the reason.",
  {
    batch_id: z.string().min(1).describe("Domain ID of the batch to place on hold."),
    reason: z.string().min(1).describe("Evidence for the contamination or safety stop."),
  },
  async ({ batch_id, reason }) => {
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    let response: Response;
    try {
      response = await fetch(`${ontologyUrl}/api/objects/batch/${encodeURIComponent(batch_id)}/actions/placeOnHold`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reason }),
      });
    } catch (cause) {
      return { isError: true, content: [{ type: "text", text: `Could not reach the ontology API at ${ontologyUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }] };
    }
    const result = await response.json().catch(() => null) as { data?: unknown; error?: string } | null;
    if (!response.ok) return { isError: true, content: [{ type: "text", text: result?.error ?? `Ontology API request failed (${response.status})` }] };
    return { content: [{ type: "text", text: JSON.stringify(result?.data ?? result, null, 2) }] };
  },
);
