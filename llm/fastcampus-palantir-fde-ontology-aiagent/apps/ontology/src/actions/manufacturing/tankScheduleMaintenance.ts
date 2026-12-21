import type { Database } from "../../db.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface TankScheduleMaintenanceParams {
  type: "inspection" | "preventive" | "corrective" | "cleaning";
  plannedAt: string;
  notes: string;
}

type Tank = Database["manufacturing.tank"];

export const tankScheduleMaintenance: ActionHandler<Tank, TankScheduleMaintenanceParams> = async (
  instance,
  params,
  context,
) => {
  if (!params) throw new ActionError("type, plannedAt, and notes are required.");

  const plannedAt = new Date(params.plannedAt);
  if (Number.isNaN(plannedAt.getTime())) {
    throw new ActionError("plannedAt must be a valid datetime.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const tank = await trx
      .selectFrom("manufacturing.tank")
      .selectAll()
      .where("id", "=", instance.id)
      .forUpdate()
      .executeTakeFirst();

    if (!tank) throw new ActionError(`Tank ${instance.id} no longer exists.`, 409);

    const fermentingBatch = await trx
      .selectFrom("manufacturing.batch")
      .select(["id"])
      .where("assigned_tank_id", "=", instance.id)
      .where("status", "=", "fermenting")
      .executeTakeFirst();
    if (fermentingBatch) {
      throw new ActionError(
        `Tank ${instance.id} cannot be taken offline while batch ${fermentingBatch.id} is fermenting.`,
        409,
      );
    }

    const updatedTank = await trx
      .updateTable("manufacturing.tank")
      .set({ status: "maintenance" })
      .where("id", "=", instance.id)
      .returningAll()
      .executeTakeFirstOrThrow();

    const maintenanceLog = await trx
      .insertInto("manufacturing.maintenance_log")
      .values({
        id: `ML-${instance.id}-${crypto.randomUUID()}`,
        target_type: "tank",
        target_id: instance.id,
        type: params.type,
        status: "scheduled",
        started_at: plannedAt,
        completed_at: null,
        notes: params.notes,
      })
      .returningAll()
      .executeTakeFirstOrThrow();

    await trx.withSchema("manufacturing").insertInto("audit_log").values({
      action_type_id: context.action.id,
      action_api_name: context.action.api_name,
      target_type_id: context.objectType.id,
      target_type_api_name: context.objectType.api_name,
      target_id: instance.id,
      actor: context.actor,
      params: {
        type: params.type,
        plannedAt: params.plannedAt,
        notes: params.notes,
        ...(context.authorizedByProposal ? { authorizedByProposal: context.authorizedByProposal } : {}),
      },
      result: { tank: updatedTank, maintenanceLog },
    }).executeTakeFirst();

    return { tank: updatedTank, maintenanceLog };
  });
};
