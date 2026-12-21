import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";
import { createPlanningProposal } from "./planningProposals.ts";

export const propose_batch_extend_rest = tool(
  "propose_batch_extend_rest",
  "Propose adding recovery time to a batch when fermentation needs more time and its current conditions are safe or improving. This changes only that batch's planned transfer.",
  {
    batch_id: z.string().min(1).describe("Domain ID of the batch."),
    additional_days: z.number().positive().describe("Number of days to add to this batch's planned transfer date."),
    rationale: z.string().min(1).describe("Evidence-weighted reason for extending this batch's rest."),
  },
  async ({ batch_id, additional_days, rationale }) => {
    try {
      const id = await createPlanningProposal({
        type: "batch.extendRest",
        targetId: batch_id,
        params: { additionalDays: additional_days },
        rationale,
      });
      return { content: [{ type: "text", text: id }] };
    } catch (cause) {
      return { isError: true, content: [{ type: "text", text: cause instanceof Error ? cause.message : String(cause) }] };
    }
  },
);
