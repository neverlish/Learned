import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const claim_auto_approve = tool(
  "claim_auto_approve",
  "Auto-approve a filed claim when its policy, timing, documents, amount, and cited coverage limit satisfy the claim action checks.",
  {
    claim_id: z.string().min(1).describe("Domain ID of the claim to auto-approve."),
    reason: z.string().min(1).describe("Evidence-based reason the claim qualifies for auto-approval."),
    cited_clause_ids: z.array(z.string().min(1)).min(1).describe("CoverageClause IDs supporting the approval; at least one must have sufficient limitAmount."),
    approved_amount: z.number().positive().describe("Amount to approve, not exceeding the claimed amount or a cited clause limit."),
  },
  async ({ claim_id, reason, cited_clause_ids, approved_amount }) => {
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    let response: Response;
    try {
      response = await fetch(`${ontologyUrl}/api/objects/claim/${encodeURIComponent(claim_id)}/actions/autoApprove`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reason, citedClauseIds: cited_clause_ids, approvedAmount: approved_amount }),
      });
    } catch (cause) {
      return { isError: true, content: [{ type: "text", text: `Could not reach the ontology API at ${ontologyUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }] };
    }
    const result = await response.json().catch(() => null) as { data?: unknown; error?: string } | null;
    if (!response.ok) return { isError: true, content: [{ type: "text", text: result?.error ?? `Ontology API request failed (${response.status})` }] };
    return { content: [{ type: "text", text: JSON.stringify(result?.data ?? result, null, 2) }] };
  },
);
