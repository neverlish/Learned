import { runAgent } from "../../run-agent.ts";
import { get_object } from "../../tools/shared/getObject.ts";
import { query_objects } from "../../tools/shared/queryObjects.ts";

const question = process.argv.slice(2).join(" ").trim();
if (!question) {
  throw new Error("Pass an analytics question as a command-line argument.");
}

const answer = await runAgent({
  identity: "analytics-agent",
  prompt: question,
  tools: [query_objects, get_object],
  options: {
    systemPrompt: "You are a brewery operations analyst. You help operators understand the current state of production by querying the ontology. Always cite specific object IDs when answering. Don't speculate about data you haven't queried. If you can't answer with the available tools, say so.",
  },
});
process.stdout.write(`${answer}\n`);
