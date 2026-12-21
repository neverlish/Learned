import type { Database } from "../../db.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface ClaimAutoApproveParams {
  reason: string;
  citedClauseIds: string[];
  approvedAmount: number;
}

type Claim = Database["insurance.claim"];

export const claimAutoApprove: ActionHandler<Claim, ClaimAutoApproveParams> = async (instance, params, context) => {
  if (!params || typeof params.reason !== "string" || !params.reason.trim()) {
    throw new ActionError("reason is required.");
  }
  if (!Array.isArray(params.citedClauseIds) || params.citedClauseIds.length === 0
    || params.citedClauseIds.some((id) => typeof id !== "string" || !id.trim())) {
    throw new ActionError("citedClauseIds must contain at least one clause ID.");
  }
  if (typeof params.approvedAmount !== "number" || !Number.isFinite(params.approvedAmount) || params.approvedAmount <= 0) {
    throw new ActionError("approvedAmount must be a positive number.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const claim = await trx.selectFrom("insurance.claim").selectAll().where("id", "=", instance.id).forUpdate().executeTakeFirst();
    if (!claim) throw new ActionError(`Claim ${instance.id} no longer exists.`, 409);
    if (claim.status !== "filed") throw new ActionError(`Claim ${claim.id} must be filed to auto-approve (status: '${claim.status}').`, 409);

    const policy = await trx.selectFrom("insurance.policy").selectAll().where("id", "=", claim.policy_id).executeTakeFirst();
    if (!policy) throw new ActionError(`Claim ${claim.id} has no linked policy.`, 409);
    if (policy.status !== "active") throw new ActionError(`Policy ${policy.id} is not active.`, 409);

    const incidentDate = new Date(claim.incident_date);
    const filedDate = new Date(claim.filed_date);
    const policyStart = new Date(policy.start_date);
    const policyEnd = new Date(policy.end_date);
    if ([incidentDate, filedDate, policyStart, policyEnd].some((date) => Number.isNaN(date.getTime()))) {
      throw new ActionError("Claim or policy dates are invalid.", 409);
    }
    if (incidentDate < policyStart || incidentDate > policyEnd) {
      throw new ActionError(`Incident date for claim ${claim.id} falls outside policy ${policy.id}'s term.`, 409);
    }
    const elapsedDays = (filedDate.getTime() - incidentDate.getTime()) / 86_400_000;
    if (elapsedDays < 0 || elapsedDays > policy.reporting_window_days) {
      throw new ActionError(`Claim ${claim.id} was filed outside policy ${policy.id}'s ${policy.reporting_window_days}-day reporting window.`, 409);
    }
    if (!claim.documents_complete) throw new ActionError(`Claim ${claim.id} is missing required documents.`, 409);
    const amountClaimed = Number(claim.amount_claimed);
    if (params.approvedAmount > amountClaimed) {
      throw new ActionError("approvedAmount cannot exceed amountClaimed.");
    }

    const qualifyingClause = await trx.selectFrom("insurance.coverage_clause")
      .select(["id", "limit_amount"])
      .where("id", "in", params.citedClauseIds.map((id) => id.trim()))
      .where("limit_amount", "is not", null)
      .execute();
    if (!qualifyingClause.some((clause) => Number(clause.limit_amount) >= params.approvedAmount)) {
      throw new ActionError("At least one cited CoverageClause must have a limitAmount greater than or equal to approvedAmount.");
    }

    const updatedClaim = await trx.updateTable("insurance.claim").set({ status: "autoApproved" })
      .where("id", "=", claim.id).returningAll().executeTakeFirstOrThrow();
    await trx.withSchema("insurance").insertInto("audit_log").values({
      action_type_id: context.action.id,
      action_api_name: context.action.api_name,
      target_type_id: context.objectType.id,
      target_type_api_name: context.objectType.api_name,
      target_id: claim.id,
      actor: context.callerIdentity ?? context.actor,
      params: {
        reason: params.reason.trim(),
        citedClauseIds: params.citedClauseIds.map((id) => id.trim()),
        approvedAmount: params.approvedAmount,
      },
      result: updatedClaim,
    }).executeTakeFirst();

    return updatedClaim;
  });
};
