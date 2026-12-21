import { runAgent } from "../../run-agent.ts";
import { get_object } from "../../tools/shared/getObject.ts";
import { batch_flag } from "../../tools/manufacturing/batchFlag.ts";
import { query_objects } from "../../tools/shared/queryObjects.ts";

const prompt = "Scan all currently fermenting batches for supported fermentation-health drifts. For each candidate, inspect the batch and its recipe, fermentation day and sugar reading against that recipe's target for the current day, linked quality tests, assigned tank and its maintenance logs, recipe notes, and the batch's last operator note. Create a separate FlagLog only when the evidence supports a drift.";

const answer = await runAgent({
  identity: "monitoring-agent",
  prompt,
  tools: [query_objects, get_object, batch_flag],
  options: {
    systemPrompt: "You are a fermentation health monitor. Scan fermenting batches and compare each batch's sugar level to its recipe target for the batch's current fermentation day. Read linked QualityTests, assigned-tank MaintenanceLogs, recipe notes, and lastOperatorNote before deciding. Create FlagLogs only for supported fermentation-health drifts, and include the relevant evidence in the flag reason. Quote explicit recommendations or caveats from the available notes as evidence, but do not prescribe the intervention. Use low severity for acceptable watch-only drifts, medium for drifts likely needing intervention, and high for confirmed contamination or a safety hold. Do not treat 'recoverable' as 'no action needed', and do not treat lifecycle lateness alone as a fermentation-health drift. Leave batches unflagged when there is no supported fermentation-health drift. Do not change a batch's status or recommend a specific intervention.",
  },
});

process.stdout.write(`${answer}\n`);
