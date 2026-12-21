import { Validator, type Schema } from "@cfworker/json-schema";
import { Hono } from "hono";
import { sql } from "kysely";
import { ACTIVE_ONTOLOGY_SCHEMA, db, isInstanceSchema, isInstanceTable, META_SCHEMA, type ObjectTypeTable, type QualifiedInstanceTable } from "../db.ts";
import { businessActionHandlers } from "../actions/registry.ts";
import { proposalApprove, proposalEscalate, proposalReject } from "../actions/shared/proposalActions.ts";
import { ActionError, type ActionContext } from "../actions/types.ts";

export const actionRoutes = new Hono();

type InstanceRecord = Record<string, unknown>;

// The implementations keep their concrete instance and parameter types; this
// map is the intentionally dynamic dispatch boundary from URL metadata.
const actionHandlers = {
  ...businessActionHandlers,
  "proposal.approve": proposalApprove,
  "proposal.reject": proposalReject,
  "proposal.escalate": proposalEscalate,
};

function instanceTable(type: ObjectTypeTable): QualifiedInstanceTable | undefined {
  if (type.schema !== ACTIVE_ONTOLOGY_SCHEMA || !isInstanceSchema(type.schema) || !isInstanceTable(type.datasource_table)) {
    return undefined;
  }
  return `${type.schema}.${type.datasource_table}` as QualifiedInstanceTable;
}

actionRoutes.post("/:type/:id/actions/:actionName", async (c) => {
  const typeApiName = c.req.param("type");
  const objectType = await db
    .withSchema(META_SCHEMA)
    .selectFrom("object_type")
    .selectAll()
    .where("api_name", "=", typeApiName)
    .where("schema", "=", ACTIVE_ONTOLOGY_SCHEMA)
    .executeTakeFirst();

  if (!objectType) return c.json({ error: "Object type not found" }, 404);

  const table = instanceTable(objectType);
  if (!table) return c.json({ error: "Object type has an unsupported datasource" }, 400);

  const actionName = c.req.param("actionName");
  const action = await db
    .withSchema(META_SCHEMA)
    .selectFrom("action_type")
    .selectAll()
    .where("object_type_id", "=", objectType.id)
    .where("api_name", "=", actionName)
    .executeTakeFirst();

  if (!action) return c.json({ error: "Action not found" }, 404);

  const callerIdentity = c.req.header("x-caller-identity")?.trim() || "system";
  const callerList = action.allowed_callers;
  const restricted = Array.isArray(callerList) && callerList.length > 0;
  const allowed = !restricted || callerList.includes(callerIdentity);
  const accessReason = !restricted
    ? "No caller allow-list configured; access is unrestricted."
    : allowed
      ? "Caller identity is present in the action allow-list."
      : "Caller identity is not present in the action allow-list.";

  await db.withSchema(META_SCHEMA).insertInto("access_log").values({
    caller_identity: callerIdentity,
    action_type: `${objectType.api_name}.${action.api_name}`,
    target_type: objectType.api_name,
    target_id: c.req.param("id"),
    decision: allowed ? "allowed" : "denied",
    reason: accessReason,
  }).executeTakeFirst();

  if (!allowed) return c.json({ error: accessReason }, 403);

  let params: unknown;
  try {
    params = await c.req.json();
  } catch {
    return c.json({ error: "Request body must contain valid JSON" }, 400);
  }

  if (!action.parameter_schema || typeof action.parameter_schema !== "object") {
    return c.json({ error: "Action has an invalid parameter schema" }, 500);
  }

  const validation = new Validator(action.parameter_schema as Schema).validate(params);
  if (!validation.valid) {
    return c.json({ error: "Action parameters are invalid", details: validation.errors }, 400);
  }

  const idProperty = await db
    .withSchema(META_SCHEMA)
    .selectFrom("property")
    .selectAll()
    .where("object_type_id", "=", objectType.id)
    .where("is_primary_key", "=", true)
    .executeTakeFirst();

  if (!idProperty || !/^[a-z_][a-z0-9_]*$/.test(idProperty.datasource_column)) {
    return c.json({ error: "Object type has no valid primary-key mapping" }, 500);
  }

  const instance = (await db
    .selectFrom(table)
    .selectAll()
    .where(sql<boolean>`${sql.id(idProperty.datasource_column)} = ${c.req.param("id")}`)
    .executeTakeFirst()) as InstanceRecord | undefined;

  if (!instance) return c.json({ error: "Object not found" }, 404);

  const handlerKey = `${objectType.api_name}.${action.api_name}`;
  if (!Object.hasOwn(actionHandlers, handlerKey)) {
    return c.json({ error: `No handler is registered for ${handlerKey}` }, 501);
  }

  const handler = actionHandlers[handlerKey as keyof typeof actionHandlers];
  const context: ActionContext = {
    db,
    objectType,
    action,
    actor: c.req.header("x-actor")?.trim() || "anonymous",
    callerIdentity,
  };

  try {
    const result = await handler(instance as never, params as never, context);
    return c.json({ data: result });
  } catch (error) {
    if (error instanceof ActionError) {
      return c.json({ error: error.message }, error.status);
    }
    throw error;
  }
});
