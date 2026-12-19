import { Hono } from "hono";
import { db, INSTANCE_TABLES, isInstanceSchema, isInstanceTable, META_SCHEMA } from "../db.ts";

export const metaRoutes = new Hono();

metaRoutes.get("/meta/types", async (c) => {
  const types = await db
    .withSchema(META_SCHEMA)
    .selectFrom("object_type")
    .selectAll()
    .orderBy("name")
    .execute();

  const data = await Promise.all(types.map(async (type) => {
    let instance_count = 0;
    if (isInstanceSchema(type.schema) && isInstanceTable(type.datasource_table)
      && (INSTANCE_TABLES[type.schema] as readonly string[]).includes(type.datasource_table)) {
      const result = await db
        .selectFrom(`${type.schema}.${type.datasource_table}` as `${typeof type.schema}.${typeof type.datasource_table}`)
        .select(({ fn }) => fn.countAll<number>().as("count"))
        .executeTakeFirst();
      instance_count = Number(result?.count ?? 0);
    }
    return { ...type, instance_count };
  }));

  return c.json({ data });
});

metaRoutes.patch("/meta/types/:type", async (c) => {
  const apiName = c.req.param("type");
  const body = await c.req.json<{ display_name?: unknown; description?: unknown }>().catch(() => null);
  if (!body || Object.keys(body).length === 0) {
    return c.json({ error: "Provide display_name or description" }, 400);
  }

  const updates: { name?: string; description?: string | null } = {};
  if ("display_name" in body) {
    if (typeof body.display_name !== "string" || !body.display_name.trim()) {
      return c.json({ error: "display_name must be a non-empty string" }, 400);
    }
    updates.name = body.display_name.trim();
  }
  if ("description" in body) {
    if (body.description !== null && typeof body.description !== "string") {
      return c.json({ error: "description must be a string or null" }, 400);
    }
    updates.description = typeof body.description === "string" ? body.description.trim() || null : null;
  }

  const updated = await db
    .withSchema(META_SCHEMA)
    .updateTable("object_type")
    .set(updates)
    .where("api_name", "=", apiName)
    .returningAll()
    .executeTakeFirst();

  if (!updated) return c.json({ error: "Object type not found" }, 404);
  return c.json({ object_type: updated });
});

metaRoutes.get("/meta/types/:type", async (c) => {
  const apiName = c.req.param("type");
  const objectType = await db
    .withSchema(META_SCHEMA)
    .selectFrom("object_type")
    .selectAll()
    .where("api_name", "=", apiName)
    .executeTakeFirst();

  if (!objectType) return c.json({ error: "Object type not found" }, 404);

  const [properties, outbound, inbound, actions] = await Promise.all([
    db
      .withSchema(META_SCHEMA)
      .selectFrom("property")
      .selectAll()
      .where("object_type_id", "=", objectType.id)
      .orderBy("api_name")
      .execute(),
    db
      .withSchema(META_SCHEMA)
      .selectFrom("link")
      .selectAll()
      .where("source_type_id", "=", objectType.id)
      .orderBy("api_name")
      .execute(),
    db
      .withSchema(META_SCHEMA)
      .selectFrom("link")
      .selectAll()
      .where("target_type_id", "=", objectType.id)
      .orderBy("inverse_api_name")
      .execute(),
    db
      .withSchema(META_SCHEMA)
      .selectFrom("action_type")
      .selectAll()
      .where("object_type_id", "=", objectType.id)
      .orderBy("api_name")
      .execute(),
  ]);

  return c.json({
    object_type: objectType,
    properties,
    links: { outbound, inbound },
    actions,
  });
});
