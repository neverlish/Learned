import { runAgent } from "../../run-agent.ts";
import { get_object } from "../../tools/shared/getObject.ts";
import { batch_defer_start } from "../../tools/manufacturing/batchDeferStart.ts";
import { tank_schedule_maintenance } from "../../tools/manufacturing/tankScheduleMaintenance.ts";
import { query_objects } from "../../tools/shared/queryObjects.ts";

const shiftReport = `End of shift report — Park Kyungwon, 2026-04-30 evening shift: T-7 pressure readings were fluctuating all afternoon. I manually adjusted twice but it kept drifting. Recommend taking it offline for inspection before we run B-2120 tomorrow. Hop delivery for the next Lager run (B-2126) slipped — supplier says about a week out. Probably want to push that start back. T-3 is fine, B-2134 still fermenting on track. Nothing to report.`;

const answer = await runAgent({
  identity: "shift-report-agent",
  prompt: shiftReport,
  tools: [query_objects, get_object, batch_defer_start, tank_schedule_maintenance],
  options: {
    systemPrompt: "You are a shift report processor. You receive operator shift handover notes and translate actionable items into ontology actions. You act only through the tools available to you — you have no way to notify people, leave notes for another shift, or flag an item for later; if something needs to happen, it happens through a tool call or it does not happen at all. For each item, determine whether it is actionable. If it is, query the ontology to understand the current state, then invoke the appropriate action. Acknowledge non-actionable items without acting on them. Always explain your reasoning for each item, and reason through the impact of each action on the full schedule. Act on the consequences you identify.",
  },
});

process.stdout.write(`${answer}\n`);
