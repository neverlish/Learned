import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";
import { createPlanningProposal } from "./planningProposals.ts";

export const propose_batch_schedule_early_transfer = tool(
  "propose_batch_schedule_early_transfer",
  "Propose an earlier planned transfer when remaining in current fermentation or conditioning conditions is increasing risk. It does not validate vessel availability.",
  {
    batch_id: z.string().min(1).describe("Domain ID of the batch."),
    planned_at: z.string().datetime().describe("Earlier planned transfer datetime in ISO 8601 format."),
    rationale: z.string().min(1).describe("Evidence-weighted reason that staying in the current conditions is a risk."),
  },
  async ({ batch_id, planned_at, rationale }) => {
    try {
      const id = await createPlanningProposal({
        type: "batch.scheduleEarlyTransfer",
        targetId: batch_id,
        params: { plannedAt: planned_at },
        rationale,
      });
      return { content: [{ type: "text", text: id }] };
    } catch (cause) {
      return { isError: true, content: [{ type: "text", text: cause instanceof Error ? cause.message : String(cause) }] };
    }
  },
);
