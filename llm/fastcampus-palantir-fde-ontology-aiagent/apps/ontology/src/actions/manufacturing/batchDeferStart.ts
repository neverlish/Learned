import type { Database } from "../../db.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface BatchDeferStartParams {
  newPlannedStart: string;
}

type Batch = Database["manufacturing.batch"];

export const batchDeferStart: ActionHandler<Batch, BatchDeferStartParams> = async (
  instance,
  params,
  context,
) => {
  if (instance.status !== "queued") {
    throw new ActionError(
      `Batch ${instance.id} cannot be deferred because its status is '${instance.status}', not 'queued'.`,
      409,
    );
  }

  if (!params) throw new ActionError("newPlannedStart is required.");
  const newPlannedStart = new Date(params.newPlannedStart);

  if (Number.isNaN(newPlannedStart.getTime())) {
    throw new ActionError("newPlannedStart must be a valid datetime.");
  }
  if (newPlannedStart.getTime() <= Date.now()) {
    throw new ActionError("newPlannedStart must be in the future.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const currentBatch = await trx
      .selectFrom("manufacturing.batch")
      .selectAll()
      .where("id", "=", instance.id)
      .forUpdate()
      .executeTakeFirst();

    if (!currentBatch) throw new ActionError(`Batch ${instance.id} no longer exists.`, 409);
    if (currentBatch.status !== "queued") {
      throw new ActionError(
        `Batch ${instance.id} cannot be deferred because its current status is '${currentBatch.status}', not 'queued'.`,
        409,
      );
    }
    if (newPlannedStart.getTime() <= Date.now()) {
      throw new ActionError("newPlannedStart must still be in the future when the action runs.");
    }

    const updatedBatch = await trx
      .updateTable("manufacturing.batch")
      .set({ planned_start: newPlannedStart })
      .where("id", "=", instance.id)
      .returningAll()
      .executeTakeFirstOrThrow();

    await trx
      .withSchema("manufacturing")
      .insertInto("audit_log")
      .values({
        action_type_id: context.action.id,
        action_api_name: context.action.api_name,
        target_type_id: context.objectType.id,
        target_type_api_name: context.objectType.api_name,
        target_id: instance.id,
        actor: context.callerIdentity ?? "system",
        params: {
          newPlannedStart: params.newPlannedStart,
          ...(context.authorizedByProposal ? { authorizedByProposal: context.authorizedByProposal } : {}),
        },
        result: updatedBatch,
      })
      .executeTakeFirst();

    return updatedBatch;
  });
};
