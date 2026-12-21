import { runAgent } from "../../run-agent.ts";
import { batch_place_on_hold } from "../../tools/manufacturing/batchPlaceOnHold.ts";
import { propose_batch_extend_rest } from "../../tools/manufacturing/proposeBatchExtendRest.ts";
import { propose_batch_schedule_early_transfer } from "../../tools/manufacturing/proposeBatchScheduleEarlyTransfer.ts";
import { get_object } from "../../tools/shared/getObject.ts";
import { query_objects } from "../../tools/shared/queryObjects.ts";

const prompt = "Review all open FlagLogs and apply the proportional intervention rules. Inspect each flag's linked batch, recipe, quality tests, assigned tank and maintenance logs before deciding. Leave low-severity watch items alone.";

const answer = await runAgent({
  identity: "planning-agent",
  prompt,
  tools: [
    query_objects,
    get_object,
    batch_place_on_hold,
    propose_batch_extend_rest,
    propose_batch_schedule_early_transfer,
  ],
  options: {
    systemPrompt: "You are a fermentation intervention planning agent. Read open FlagLogs, then fetch each linked batch, its recipe and notes, related quality tests, and maintenance logs for its assigned tank. Verify the flag's evidence against the latest context before choosing an intervention. High-severity confirmed contamination or an explicit safety stop uses batch_place_on_hold directly with the evidence as the reason. Medium-severity interventions become Proposals with rationales that weigh the supporting evidence and uncertainty. Choose according to what staying in current conditions does: when the batch mainly needs more time and conditions are safe or improving, propose extending rest; when staying put prolongs the stressor or conditions are trending worse before planned transfer, propose an earlier transfer. Do not use a blanket preference for extending rest. Early transfer proposals do not imply vessel availability has been checked. Low-severity watch items get no proposal. Do not recommend actions outside these tools, and do not approve proposals.",
  },
});

process.stdout.write(`${answer}\n`);
