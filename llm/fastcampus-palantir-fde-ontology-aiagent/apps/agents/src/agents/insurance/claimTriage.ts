import { runAgent } from "../../run-agent.ts";
import { claim_auto_approve } from "../../tools/insurance/claimAutoApprove.ts";
import { claim_flag_data_issue } from "../../tools/insurance/claimFlagDataIssue.ts";
import { propose_claim_request_more_info } from "../../tools/insurance/proposeClaimRequestMoreInfo.ts";
import { get_object } from "../../tools/shared/getObject.ts";
import { query_objects } from "../../tools/shared/queryObjects.ts";

const claimIds = ["CLM-401", "CLM-402", "CLM-403"];

const answer = await runAgent({
  identity: "claim-triage-agent",
  prompt: `Process the demo claims ${claimIds.join(", ")} using the claim triage rules. Apply eligible auto-approvals, create a request-more-information proposal for CLM-402 if its material driver-identity fact is unresolved, and flag a broken core reference on CLM-403 as a DataIssue. If any of these records already moved out of filed status, report its current status and do not repeat its prior action. For an already-open DataIssue, report it rather than creating a duplicate. Explain the evidence and decision for each claim.`,
  tools: [query_objects, get_object, claim_auto_approve, propose_claim_request_more_info, claim_flag_data_issue],
  options: {
    systemPrompt: "You are an insurance claim triage agent. Inspect filed auto claims and their policy and coverage context. Auto-approve a claim only when every required fact and check below is satisfied: the claim, customer, and policy exist; the policy is active on the incident date; coverage is affirmatively established through the clause chain; no undefeated exclusion applies; filedDate minus incidentDate is within policy.reportingWindowDays; documentsComplete is true; the full approvedAmount is no greater than amountClaimed and is within a cited applicable CoverageClause's non-null limitAmount; and the claim narrative states the facts needed to decide coverage. Gather all template-level clauses for the policy's policyTemplateId and all policy-specific clauses or riders for this exact policy. Reason in order: coverage grant, applicable exclusions or conditions, then whether an applicable rider attached to this policy explicitly overrides an exclusion. Cite clause IDs. If driver identity is material and unresolved, do not approve; create a proposal for claim.requestMoreInfo with the specific missing identity or relationship fact and a rationale tied to the clause chain. If a core reference is broken, such as a nonexistent policy or customer, call claim.flagDataIssue and stop for that claim; do not approve and do not create an ordinary claim-decision proposal. Check for an existing open DataIssue before creating a duplicate. Do not auto-deny. If a claim is clearly excluded, explain that denial requires a human-mediated action and do not call a write action for denial. If any approval criterion is uncertain or missing, do not auto-approve. Explain the facts, checks, clause chain, tool action, and result for each claim.",
  },
});

process.stdout.write(`${answer}\n`);
