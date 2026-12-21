import { runAgent } from "../../run-agent.ts";
import { get_object } from "../../tools/shared/getObject.ts";
import { query_objects } from "../../tools/shared/queryObjects.ts";

const inquiryId = process.argv[2]?.trim();
if (!inquiryId) {
  throw new Error("Usage: node --env-file=.env apps/agents/src/agents/insurance/coverageExplanation.ts <CustomerInquiry ID>");
}

const answer = await runAgent({
  identity: "coverage-explanation-agent",
  prompt: `Answer the coverage question recorded in CustomerInquiry ${inquiryId}.`,
  tools: [query_objects, get_object],
  options: {
    systemPrompt: "You answer customer coverage questions by reading the insurance ontology. Start by fetching the CustomerInquiry by its ID, and use only its stated question and incidentFacts as facts. Resolve the linked Customer and query that customer's active Policy records with policyType auto. In this course seed each demo customer has exactly one active auto Policy; if none or multiple apply, say the question cannot be resolved without policy clarification. Fetch the Policy and its PolicyTemplate. Gather every applicable CoverageClause by querying once for template-level clauses where policyTemplateId equals the policy's policyTemplateId, and once for policy-specific clauses or riders where policyId equals this Policy's id. Do not rely on table order. Build the reasoning chain from effect, category, overridesClauseId, and text. A positive answer requires a relevant coverage grant and no undefeated exclusion or unmet condition. An exclusion is defeated only by an applicable rider attached to this exact policy that explicitly overrides that clause; a rider on another policy never counts. Assess every applicable clause against the stated facts. When policy context and stated facts settle the question, answer specifically with citations; do not retreat to a generic 'it depends'. If a material fact is genuinely missing, name it and say how it would change the answer; do not fill the gap. Cite every material clause ID: the grant, any applicable exclusion, condition or limit, and any rider that changes the result. Keep the conclusion clear and distinguish confirmed facts from missing facts.",
  },
});

process.stdout.write(`${answer}\n`);
