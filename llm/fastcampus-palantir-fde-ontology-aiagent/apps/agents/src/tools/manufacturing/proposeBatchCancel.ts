import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const propose_batch_cancel = tool(
  "propose_batch_cancel",
  "Create a pending proposal to cancel a manufacturing batch.",
  {
    batch_id: z.string().min(1).describe("Domain ID of the batch to cancel."),
    reason: z.string().min(1).describe("Action-specific reason for cancelling the batch."),
    rationale: z.string().min(1).describe("Reasoning for why this cancellation should be approved."),
  },
  async ({ batch_id, reason, rationale }) => {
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
          type: "batch.cancel",
          targetId: batch_id,
          params: { reason },
          rationale,
          status: "pending",
          proposedBy: "ingredient-delivery-disruption-agent",
          proposedAt: courseNow,
        }),
      });
    } catch (cause) {
      return {
        isError: true,
        content: [{ type: "text", text: `Could not reach the ontology API at ${ontologyUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }],
      };
    }

    const result = await response.json().catch(() => null) as { data?: { id?: unknown }; error?: string } | null;
    if (!response.ok) {
      return {
        isError: true,
        content: [{ type: "text", text: result?.error ?? `Ontology API request failed (${response.status})` }],
      };
    }
    const proposalId = result?.data?.id;
    if (typeof proposalId !== "string" && typeof proposalId !== "number") {
      return { isError: true, content: [{ type: "text", text: "Proposal was created, but the API did not return its ID." }] };
    }
    return { content: [{ type: "text", text: String(proposalId) }] };
  },
);
