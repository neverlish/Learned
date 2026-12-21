import type { Database } from "../../db.ts";
import { FLAG_SEVERITIES, type FlagSeverity } from "../../schema.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface BatchFlagParams {
  reason: string;
  severity: FlagSeverity;
}

type Batch = Database["manufacturing.batch"];

export const batchFlag: ActionHandler<Batch, BatchFlagParams> = async (instance, params, context) => {
  if (!params || typeof params.reason !== "string" || !params.reason.trim()) {
    throw new ActionError("reason is required.");
  }
  if (!FLAG_SEVERITIES.includes(params.severity)) {
    throw new ActionError("severity must be low, medium, or high.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const batch = await trx
      .selectFrom("manufacturing.batch")
      .selectAll()
      .where("id", "=", instance.id)
      .forUpdate()
      .executeTakeFirst();
    if (!batch) throw new ActionError(`Batch ${instance.id} no longer exists.`, 409);

    const flagLog = await trx
      .insertInto("manufacturing.flag_log")
      .values({
        id: `FL-${instance.id}-${crypto.randomUUID()}`,
        batch_id: instance.id,
        reason: params.reason.trim(),
        severity: params.severity,
        status: "open",
        flagged_by: context.callerIdentity ?? context.actor,
        flagged_at: new Date(),
        resolved_at: null,
      })
      .returningAll()
      .executeTakeFirstOrThrow();

    await trx.withSchema("manufacturing").insertInto("audit_log").values({
      action_type_id: context.action.id,
      action_api_name: context.action.api_name,
      target_type_id: context.objectType.id,
      target_type_api_name: context.objectType.api_name,
      target_id: instance.id,
      actor: context.callerIdentity ?? context.actor,
      params: {
        reason: params.reason.trim(),
        severity: params.severity,
        ...(context.authorizedByProposal ? { authorizedByProposal: context.authorizedByProposal } : {}),
      },
      result: flagLog,
    }).executeTakeFirst();

    return flagLog;
  });
};
