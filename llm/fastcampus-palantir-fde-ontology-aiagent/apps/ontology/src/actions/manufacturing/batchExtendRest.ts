import type { Database } from "../../db.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface BatchExtendRestParams {
  additionalDays: number;
}

type Batch = Database["manufacturing.batch"];

export const batchExtendRest: ActionHandler<Batch, BatchExtendRestParams> = async (instance, params, context) => {
  if (!params || !Number.isFinite(params.additionalDays) || params.additionalDays <= 0) {
    throw new ActionError("additionalDays must be a positive number.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const batch = await trx.selectFrom("manufacturing.batch").selectAll()
      .where("id", "=", instance.id).forUpdate().executeTakeFirst();
    if (!batch) throw new ActionError(`Batch ${instance.id} no longer exists.`, 409);
    if (batch.status !== "fermenting" && batch.status !== "conditioning") {
      throw new ActionError(`Batch ${instance.id} cannot have its rest extended from status '${batch.status}'.`, 409);
    }
    if (!batch.planned_transfer_at) {
      throw new ActionError(`Batch ${instance.id} has no planned transfer date to extend.`, 409);
    }

    const plannedTransferAt = new Date(batch.planned_transfer_at.getTime() + params.additionalDays * 86_400_000);
    const updatedBatch = await trx.updateTable("manufacturing.batch")
      .set({ planned_transfer_at: plannedTransferAt })
      .where("id", "=", instance.id)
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
        additionalDays: params.additionalDays,
        ...(context.authorizedByProposal ? { authorizedByProposal: context.authorizedByProposal } : {}),
      },
      result: updatedBatch,
    }).executeTakeFirst();

    return updatedBatch;
  });
};
