import type { Database } from "../../db.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface BatchCancelParams {
  reason: string;
}

type Batch = Database["manufacturing.batch"];

export const batchCancel: ActionHandler<Batch, BatchCancelParams> = async (instance, params, context) => {
  if (!params || typeof params.reason !== "string" || !params.reason.trim()) {
    throw new ActionError("reason is required.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const currentBatch = await trx
      .selectFrom("manufacturing.batch")
      .selectAll()
      .where("id", "=", instance.id)
      .forUpdate()
      .executeTakeFirst();

    if (!currentBatch) throw new ActionError(`Batch ${instance.id} no longer exists.`, 409);
    if (currentBatch.status !== "queued" && currentBatch.status !== "fermenting") {
      throw new ActionError(
        `Batch ${instance.id} cannot be cancelled because its status is '${currentBatch.status}', not 'queued' or 'fermenting'.`,
        409,
      );
    }

    const updatedBatch = await trx
      .updateTable("manufacturing.batch")
      .set({ status: "cancelled" })
      .where("id", "=", instance.id)
      .returningAll()
      .executeTakeFirstOrThrow();

    await trx.withSchema("manufacturing").insertInto("audit_log").values({
      action_type_id: context.action.id,
      action_api_name: context.action.api_name,
      target_type_id: context.objectType.id,
      target_type_api_name: context.objectType.api_name,
      target_id: instance.id,
      actor: context.callerIdentity ?? "system",
      params: {
        reason: params.reason.trim(),
        ...(context.authorizedByProposal ? { authorizedByProposal: context.authorizedByProposal } : {}),
      },
      result: updatedBatch,
    }).executeTakeFirst();

    return updatedBatch;
  });
};
