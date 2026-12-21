import type { Database } from "../../db.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface BatchScheduleEarlyTransferParams {
  plannedAt: string;
}

type Batch = Database["manufacturing.batch"];

export const batchScheduleEarlyTransfer: ActionHandler<Batch, BatchScheduleEarlyTransferParams> = async (
  instance,
  params,
  context,
) => {
  if (!params) throw new ActionError("plannedAt is required.");
  const plannedAt = new Date(params.plannedAt);
  if (Number.isNaN(plannedAt.getTime())) throw new ActionError("plannedAt must be a valid datetime.");

  return withActionTransaction(context.db, async (trx) => {
    const batch = await trx.selectFrom("manufacturing.batch").selectAll()
      .where("id", "=", instance.id).forUpdate().executeTakeFirst();
    if (!batch) throw new ActionError(`Batch ${instance.id} no longer exists.`, 409);
    if (batch.status !== "fermenting" && batch.status !== "conditioning") {
      throw new ActionError(`Batch ${instance.id} cannot schedule an early transfer from status '${batch.status}'.`, 409);
    }
    if (!batch.planned_transfer_at) {
      throw new ActionError(`Batch ${instance.id} has no current planned transfer date.`, 409);
    }
    if (plannedAt.getTime() >= batch.planned_transfer_at.getTime()) {
      throw new ActionError("plannedAt must be earlier than the current planned transfer date.");
    }

    const updatedBatch = await trx.updateTable("manufacturing.batch")
      .set({ planned_transfer_at: plannedAt })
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
        plannedAt: params.plannedAt,
        ...(context.authorizedByProposal ? { authorizedByProposal: context.authorizedByProposal } : {}),
      },
      result: updatedBatch,
    }).executeTakeFirst();

    return updatedBatch;
  });
};
