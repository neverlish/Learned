import { Hono } from "hono";
import { db, META_SCHEMA } from "../db.ts";

export const metaRoutes = new Hono();

metaRoutes.get("/meta/types", async (c) => {
  const types = await db
    .withSchema(META_SCHEMA)
    .selectFrom("object_type")
    .selectAll()
    .orderBy("name")
    .execute();

  return c.json({ data: types });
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
