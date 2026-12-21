import type { Database } from "../../db.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface ClaimFlagDataIssueParams {
  reason: string;
}

type Claim = Database["insurance.claim"];

export const claimFlagDataIssue: ActionHandler<Claim, ClaimFlagDataIssueParams> = async (instance, params, context) => {
  if (!params || typeof params.reason !== "string" || !params.reason.trim()) {
    throw new ActionError("reason is required.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const claim = await trx.selectFrom("insurance.claim").selectAll().where("id", "=", instance.id).forUpdate().executeTakeFirst();
    if (!claim) throw new ActionError(`Claim ${instance.id} no longer exists.`, 409);

    const dataIssue = await trx.insertInto("insurance.data_issue").values({
      id: `DI-${claim.id}-${crypto.randomUUID()}`,
      claim_id: claim.id,
      reason: params.reason.trim(),
      status: "open",
    }).returningAll().executeTakeFirstOrThrow();

    await trx.withSchema("insurance").insertInto("audit_log").values({
      action_type_id: context.action.id,
      action_api_name: context.action.api_name,
      target_type_id: context.objectType.id,
      target_type_api_name: context.objectType.api_name,
      target_id: claim.id,
      actor: context.callerIdentity ?? context.actor,
      params: { reason: params.reason.trim() },
      result: dataIssue,
    }).executeTakeFirst();

    return dataIssue;
  });
};
