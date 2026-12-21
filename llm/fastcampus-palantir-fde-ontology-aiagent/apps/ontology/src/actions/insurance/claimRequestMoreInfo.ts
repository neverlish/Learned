import type { Database } from "../../db.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface ClaimRequestMoreInfoParams {
  reason: string;
  requestedInfo: string;
}

type Claim = Database["insurance.claim"];

export const claimRequestMoreInfo: ActionHandler<Claim, ClaimRequestMoreInfoParams> = async (instance, params, context) => {
  if (!params || typeof params.reason !== "string" || !params.reason.trim()) {
    throw new ActionError("reason is required.");
  }
  if (typeof params.requestedInfo !== "string" || !params.requestedInfo.trim()) {
    throw new ActionError("requestedInfo is required.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const claim = await trx.selectFrom("insurance.claim").selectAll().where("id", "=", instance.id).forUpdate().executeTakeFirst();
    if (!claim) throw new ActionError(`Claim ${instance.id} no longer exists.`, 409);
    if (claim.status !== "filed") throw new ActionError(`Claim ${claim.id} must be filed to request more information (status: '${claim.status}').`, 409);

    const updatedClaim = await trx.updateTable("insurance.claim").set({ status: "pendingReview" })
      .where("id", "=", claim.id).returningAll().executeTakeFirstOrThrow();
    await trx.withSchema("insurance").insertInto("audit_log").values({
      action_type_id: context.action.id,
      action_api_name: context.action.api_name,
      target_type_id: context.objectType.id,
      target_type_api_name: context.objectType.api_name,
      target_id: claim.id,
      actor: context.callerIdentity ?? context.actor,
      params: { reason: params.reason.trim(), requestedInfo: params.requestedInfo.trim() },
      result: updatedClaim,
    }).executeTakeFirst();

    return updatedClaim;
  });
};
