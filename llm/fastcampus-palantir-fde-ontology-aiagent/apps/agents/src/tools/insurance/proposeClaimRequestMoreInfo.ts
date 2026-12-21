import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const propose_claim_request_more_info = tool(
  "propose_claim_request_more_info",
  "Create a pending, human-review proposal to request specific missing information for a filed insurance claim.",
  {
    claim_id: z.string().min(1).describe("Domain ID of the claim needing more information."),
    reason: z.string().min(1).describe("Why the claim needs more information before it can be resolved."),
    requested_info: z.string().min(1).describe("Specific information requested from the claimant."),
    rationale: z.string().min(1).describe("Evidence-based reasoning for why this request is appropriate."),
  },
  async ({ claim_id, reason, requested_info, rationale }) => {
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    const courseNow = process.env.COURSE_NOW || new Date().toISOString();
    if (Number.isNaN(Date.parse(courseNow))) {
      return { isError: true, content: [{ type: "text", text: "COURSE_NOW is not a valid datetime." }] };
    }

    let response: Response;
    try {
      response = await fetch(`${ontologyUrl}/api/objects/proposal`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          type: "claim.requestMoreInfo",
          targetId: claim_id,
          params: { reason, requestedInfo: requested_info },
          rationale,
          status: "pending",
          proposedBy: "claim-review-agent",
          proposedAt: courseNow,
        }),
      });
    } catch (cause) {
      return { isError: true, content: [{ type: "text", text: `Could not reach the ontology API at ${ontologyUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }] };
    }
    const result = await response.json().catch(() => null) as { data?: { id?: unknown }; error?: string } | null;
    if (!response.ok) {
      return { isError: true, content: [{ type: "text", text: result?.error ?? `Ontology API request failed (${response.status})` }] };
    }
    const proposalId = result?.data?.id;
    if (typeof proposalId !== "string" && typeof proposalId !== "number") {
      return { isError: true, content: [{ type: "text", text: "Proposal was created, but the API did not return its ID." }] };
    }
    return { content: [{ type: "text", text: String(proposalId) }] };
  },
);
