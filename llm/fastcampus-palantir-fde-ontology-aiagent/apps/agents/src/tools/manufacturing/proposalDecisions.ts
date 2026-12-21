import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

async function invokeProposalDecision(
  proposalId: string,
  action: "approve" | "reject" | "escalate",
  body: Record<string, string>,
) {
  const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
  let response: Response;
  try {
    response = await fetch(`${ontologyUrl}/api/objects/proposal/${encodeURIComponent(proposalId)}/actions/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch (cause) {
    return { isError: true, content: [{ type: "text" as const, text: `Could not reach the ontology API at ${ontologyUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }] };
  }
  const result = await response.json().catch(() => null) as { data?: { status?: unknown }; error?: string } | null;
  if (!response.ok) {
    return { isError: true, content: [{ type: "text" as const, text: result?.error ?? `Ontology API request failed (${response.status})` }] };
  }
  const value = result?.data;
  return { content: [{ type: "text" as const, text: JSON.stringify(value ?? result, null, 2) }] };
}

export const proposal_approve = tool(
  "proposal_approve",
  "Approve a verified proposal and execute its proposed ontology action.",
  {
    proposal_id: z.string().min(1).describe("Proposal ID to approve."),
    decision_note: z.string().optional().describe("Optional note explaining the approval."),
  },
  async ({ proposal_id, decision_note }) => invokeProposalDecision(
    proposal_id,
    "approve",
    decision_note === undefined ? {} : { decisionNote: decision_note },
  ),
);

export const proposal_reject = tool(
  "proposal_reject",
  "Reject a proposal whose rationale is unsound or whose action is not supported by the evidence.",
  {
    proposal_id: z.string().min(1).describe("Proposal ID to reject."),
    decision_note: z.string().optional().describe("Optional note explaining why the proposal was rejected."),
  },
  async ({ proposal_id, decision_note }) => invokeProposalDecision(
    proposal_id,
    "reject",
    decision_note === undefined ? {} : { decisionNote: decision_note },
  ),
);

export const proposal_escalate = tool(
  "proposal_escalate",
  "Move a pending proposal to the escalated review lane and record the unresolved evidence concern.",
  {
    proposal_id: z.string().min(1).describe("Proposal ID to escalate."),
    note: z.string().min(1).describe("Material unsupported assumption or unresolved evidence concern."),
  },
  async ({ proposal_id, note }) => invokeProposalDecision(proposal_id, "escalate", { note }),
);
