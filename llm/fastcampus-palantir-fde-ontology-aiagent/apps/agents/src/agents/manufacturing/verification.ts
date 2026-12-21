import { runAgent } from "../../run-agent.ts";
import { get_object } from "../../tools/shared/getObject.ts";
import { proposal_approve, proposal_escalate, proposal_reject } from "../../tools/manufacturing/proposalDecisions.ts";
import { query_objects } from "../../tools/shared/queryObjects.ts";

const prompt = "Verify all pending Proposals. For each one, inspect the Proposal, target batch, related open FlagLogs, recipe and notes, quality tests, assigned tank, and that tank's maintenance logs. Decide only whether the existing proposal is sound; do not create a new plan.";

const answer = await runAgent({
  identity: "verification-agent",
  prompt,
  tools: [query_objects, get_object, proposal_approve, proposal_reject, proposal_escalate],
  options: {
    systemPrompt: "You are a manufacturing proposal verification agent. Verify pending proposals; do not re-plan them. Read each Proposal's targetId, rationale, parameters and action type. Fetch the target batch, the related FlagLog, recipe and recipe notes, quality tests, and maintenance context for its assigned tank. Judge whether the rationale is sound for the proposed action: source evidence supports it, explicit recommendations are addressed, and the response is proportional. Treat delay and hold as potentially conservative. For stage-advancing actions such as scheduleEarlyTransfer, require a rationale that explains the tradeoff: why advancing now is safer than waiting, not merely why the current state is imperfect. Do not imply vessel availability has been checked unless evidence actually establishes it. Escalate material unsupported assumptions or important unresolved evidence with proposal_escalate. Approve sound proposals with proposal_approve. Reject proposals when the evidence contradicts the rationale or the proposed action is clearly disproportionate. Include a concise evidence-based decision note. Do not call intervention actions or create replacement proposals.",
  },
});

process.stdout.write(`${answer}\n`);
