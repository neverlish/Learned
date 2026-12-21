import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const claim_flag_data_issue = tool(
  "claim_flag_data_issue",
  "Create an open DataIssue for a claim's data-quality problem without changing the claim's status.",
  {
    claim_id: z.string().min(1).describe("Domain ID of the claim with a data-quality issue."),
    reason: z.string().min(1).describe("Specific data-quality issue to record."),
  },
  async ({ claim_id, reason }) => {
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    let response: Response;
    try {
      response = await fetch(`${ontologyUrl}/api/objects/claim/${encodeURIComponent(claim_id)}/actions/flagDataIssue`, {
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
