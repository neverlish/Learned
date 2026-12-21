import { Hono } from "hono";
import { sql } from "kysely";
import {
  db,
  ACTIVE_ONTOLOGY_SCHEMA,
  INSTANCE_TABLES,
  isInstanceSchema,
  isInstanceTable,
  META_SCHEMA,
  type ObjectTypeTable,
  type PropertyTable,
  type QualifiedInstanceTable,
} from "../db.ts";

export const objectRoutes = new Hono();

type InstanceRecord = Record<string, unknown>;

function validatePropertyValue(property: PropertyTable, value: unknown): string | undefined {
  if (value === null) return property.required ? "must not be null" : undefined;

  switch (property.data_type) {
    case "string":
    case "text":
    case "enum":
      return typeof value === "string" ? undefined : "must be a string";
    case "integer":
      return typeof value === "number" && Number.isInteger(value) ? undefined : "must be an integer";
    case "number":
      return typeof value === "number" && Number.isFinite(value) ? undefined : "must be a finite number";
    case "boolean":
      return typeof value === "boolean" ? undefined : "must be a boolean";
    case "datetime":
      return typeof value === "string" && !Number.isNaN(Date.parse(value)) ? undefined : "must be a valid datetime string";
    case "json":
      return undefined;
    case "string[]":
      return Array.isArray(value) && value.every((item) => typeof item === "string")
        ? undefined
        : "must be an array of strings";
    default:
      return `uses unsupported metadata type '${property.data_type}'`;
  }
}

async function findType(apiName: string): Promise<ObjectTypeTable | undefined> {
  const byApiName = await db
    .withSchema(META_SCHEMA)
    .selectFrom("object_type")
    .selectAll()
    .where("api_name", "=", apiName)
    .where("schema", "=", ACTIVE_ONTOLOGY_SCHEMA)
    .executeTakeFirst();
  if (byApiName) return byApiName;

  return db
    .withSchema(META_SCHEMA)
    .selectFrom("object_type")
    .selectAll()
    .where(sql<boolean>`lower(name) = lower(${apiName})`)
    .where("schema", "=", ACTIVE_ONTOLOGY_SCHEMA)
    .executeTakeFirst();
}

async function typeProperties(typeId: string): Promise<PropertyTable[]> {
  return db
    .withSchema(META_SCHEMA)
    .selectFrom("property")
    .selectAll()
    .where("object_type_id", "=", typeId)
    .execute();
}

function validatedInstanceTable(type: ObjectTypeTable): QualifiedInstanceTable | undefined {
  if (!isInstanceSchema(type.schema) || !isInstanceTable(type.datasource_table)) {
    return undefined;
  }

  if (!(INSTANCE_TABLES[type.schema] as readonly string[]).includes(type.datasource_table)) {
    return undefined;
  }

  return `${type.schema}.${type.datasource_table}` as QualifiedInstanceTable;
}

function primaryKey(properties: PropertyTable[]): PropertyTable | undefined {
  return properties.find((property) => property.is_primary_key);
}

function cardinalityIsArray(cardinality: string, direction: "outbound" | "inbound"): boolean {
  if (cardinality === "many_to_many") return true;
  if (direction === "outbound") return cardinality === "one_to_many";
  return cardinality === "many_to_one";
}

objectRoutes.post("/:type", async (c) => {
  const objectType = await findType(c.req.param("type"));
  if (!objectType) return c.json({ error: "Object type not found" }, 404);

  const table = validatedInstanceTable(objectType);
  if (!table) return c.json({ error: "Object type has an unsupported datasource" }, 400);

  let body: unknown;
  try {
    body = await c.req.json();
  } catch {
    return c.json({ error: "Request body must contain valid JSON" }, 400);
  }
  if (!body || typeof body !== "object" || Array.isArray(body)) {
    return c.json({ error: "Request body must be a JSON object" }, 400);
  }

  const properties = await typeProperties(objectType.id);
  const propertyByApiName = new Map(properties.map((property) => [property.api_name, property]));
  const input = body as Record<string, unknown>;
  const values: Record<string, unknown> = {};
  const errors: Record<string, string> = {};

  for (const apiName of Object.keys(input)) {
    if (!propertyByApiName.has(apiName)) errors[apiName] = "is not a property of this object type";
  }
  for (const property of properties) {
    if (!/^[a-z_][a-z0-9_]*$/.test(property.datasource_column)) {
      return c.json({ error: `Invalid datasource column for ${property.api_name}` }, 500);
    }
    const hasValue = Object.hasOwn(input, property.api_name);
    if (!hasValue) {
      if (property.required) errors[property.api_name] = "is required";
      continue;
    }

    const value = input[property.api_name];
    const validationError = validatePropertyValue(property, value);
    if (validationError) {
      errors[property.api_name] = validationError;
      continue;
    }
    values[property.datasource_column] = value;
  }

  if (Object.keys(errors).length) {
    return c.json({ error: "Object properties are invalid", details: errors }, 400);
  }
  if (!Object.keys(values).length) {
    return c.json({ error: "At least one property value is required" }, 400);
  }

  const created = await db
    .insertInto(table)
    .values(values as never)
    .returningAll()
    .executeTakeFirst();
  if (!created) return c.json({ error: "Object could not be created" }, 500);

  return c.json({ type: objectType.api_name, data: created }, 201);
});

objectRoutes.get("/:type", async (c) => {
  const objectType = await findType(c.req.param("type"));
  if (!objectType) return c.json({ error: "Object type not found" }, 404);

  const table = validatedInstanceTable(objectType);
  if (!table) return c.json({ error: "Object type has an unsupported datasource" }, 400);

  const properties = await typeProperties(objectType.id);
  const propertyByApiName = new Map(properties.map((property) => [property.api_name, property]));
  const params = c.req.query();
  const rawLimit = params.limit;
  const rawOffset = params.offset;
  const limit = rawLimit === undefined ? 100 : Number(rawLimit);
  const offset = rawOffset === undefined ? 0 : Number(rawOffset);

  if (!Number.isInteger(limit) || limit < 1 || limit > 500) {
    return c.json({ error: "limit must be an integer between 1 and 500" }, 400);
  }
  if (!Number.isInteger(offset) || offset < 0) {
    return c.json({ error: "offset must be a non-negative integer" }, 400);
  }

  let query = db.selectFrom(table).selectAll().limit(limit).offset(offset);
  for (const [apiName, value] of Object.entries(params)) {
    if (apiName === "limit" || apiName === "offset") continue;

    const property = propertyByApiName.get(apiName);
    if (!property) return c.json({ error: `Unknown property filter: ${apiName}` }, 400);
    if (!/^[a-z_][a-z0-9_]*$/.test(property.datasource_column)) {
      return c.json({ error: `Invalid datasource column for ${apiName}` }, 400);
    }

    query = query.where(sql<boolean>`${sql.id(property.datasource_column)} = ${value}`);
  }

  const rows = await query.execute();
  return c.json({ type: objectType.api_name, data: rows });
});

objectRoutes.post("/:type/query", async (c) => {
  const objectType = await findType(c.req.param("type"));
  if (!objectType) return c.json({ error: "Object type not found" }, 404);

  const table = validatedInstanceTable(objectType);
  if (!table) return c.json({ error: "Object type has an unsupported datasource" }, 400);

  const body = await c.req.json().catch(() => null) as { filters?: unknown; limit?: unknown } | null;
  if (!body || (body.filters !== undefined && !Array.isArray(body.filters))) {
    return c.json({ error: "Request body must contain a filters array" }, 400);
  }
  const limit = body.limit === undefined ? 100 : body.limit;
  if (typeof limit !== "number" || !Number.isInteger(limit) || limit < 1 || limit > 500) {
    return c.json({ error: "limit must be an integer between 1 and 500" }, 400);
  }

  const properties = await typeProperties(objectType.id);
  const propertyByApiName = new Map(properties.map((property) => [property.api_name, property]));
  const validOperators = new Set(["eq", "neq", "gt", "gte", "lt", "lte", "in", "contains", "isNull", "isNotNull"]);
  let query = db.selectFrom(table).selectAll().limit(limit);

  for (const [index, item] of (body.filters ?? []).entries()) {
    if (!item || typeof item !== "object" || Array.isArray(item)) {
      return c.json({ error: `filters[${index}] must be an object` }, 400);
    }
    const filter = item as { property?: unknown; op?: unknown; value?: unknown };
    if (typeof filter.property !== "string" || typeof filter.op !== "string" || !validOperators.has(filter.op)) {
      return c.json({ error: `filters[${index}] must have a property and a supported op` }, 400);
    }
    if (filter.op !== "isNull" && filter.op !== "isNotNull" && !("value" in filter)) {
      return c.json({ error: `filters[${index}].value is required for ${filter.op}` }, 400);
    }
    if (filter.op === "in" && !Array.isArray(filter.value)) {
      return c.json({ error: `filters[${index}].value must be an array for in` }, 400);
    }
    if (filter.op === "contains" && typeof filter.value !== "string") {
      return c.json({ error: `filters[${index}].value must be a string for contains` }, 400);
    }

    const property = propertyByApiName.get(filter.property);
    if (!property) return c.json({ error: `Unknown property filter: ${filter.property}` }, 400);
    if (!/^[a-z_][a-z0-9_]*$/.test(property.datasource_column)) {
      return c.json({ error: `Invalid datasource column for ${filter.property}` }, 400);
    }
    const column = sql.id(property.datasource_column);
    const value = filter.value;
    switch (filter.op) {
      case "eq": query = query.where(sql<boolean>`${column} = ${value}`); break;
      case "neq": query = query.where(sql<boolean>`${column} <> ${value}`); break;
      case "gt": query = query.where(sql<boolean>`${column} > ${value}`); break;
      case "gte": query = query.where(sql<boolean>`${column} >= ${value}`); break;
      case "lt": query = query.where(sql<boolean>`${column} < ${value}`); break;
      case "lte": query = query.where(sql<boolean>`${column} <= ${value}`); break;
      case "in": query = query.where(sql<boolean>`${column} = ANY(${value})`); break;
      case "contains": query = query.where(sql<boolean>`${column}::text ILIKE ${`%${value}%`}`); break;
      case "isNull": query = query.where(sql<boolean>`${column} IS NULL`); break;
      case "isNotNull": query = query.where(sql<boolean>`${column} IS NOT NULL`); break;
    }
  }

  const rows = await query.execute();
  return c.json({ type: objectType.api_name, data: rows });
});

objectRoutes.get("/:type/:id", async (c) => {
  const objectType = await findType(c.req.param("type"));
  if (!objectType) return c.json({ error: "Object type not found" }, 404);

  const table = validatedInstanceTable(objectType);
  if (!table) return c.json({ error: "Object type has an unsupported datasource" }, 400);

  const properties = await typeProperties(objectType.id);
  const idProperty = primaryKey(properties);
  if (!idProperty || !/^[a-z_][a-z0-9_]*$/.test(idProperty.datasource_column)) {
    return c.json({ error: "Object type has no valid primary-key mapping" }, 500);
  }

  const instance = (await db
    .selectFrom(table)
    .selectAll()
    .where(sql<boolean>`${sql.id(idProperty.datasource_column)} = ${c.req.param("id")}`)
    .executeTakeFirst()) as InstanceRecord | undefined;

  if (!instance) return c.json({ error: "Object not found" }, 404);

  const [outboundLinks, inboundLinks] = await Promise.all([
    db
      .withSchema(META_SCHEMA)
      .selectFrom("link")
      .selectAll()
      .where("source_type_id", "=", objectType.id)
      .execute(),
    db
      .withSchema(META_SCHEMA)
      .selectFrom("link")
      .selectAll()
      .where("target_type_id", "=", objectType.id)
      .execute(),
  ]);

  const resolvedLinks: Record<string, unknown> = {};

  for (const link of outboundLinks) {
    const [viaProperty, targetType] = await Promise.all([
      db
        .withSchema(META_SCHEMA)
        .selectFrom("property")
        .selectAll()
        .where("id", "=", link.via_property_id)
        .executeTakeFirst(),
      db
        .withSchema(META_SCHEMA)
        .selectFrom("object_type")
        .selectAll()
        .where("id", "=", link.target_type_id)
        .executeTakeFirst(),
    ]);

    if (!viaProperty || viaProperty.object_type_id !== objectType.id || !targetType) continue;
    if (!/^[a-z_][a-z0-9_]*$/.test(viaProperty.datasource_column)) continue;

    const targetTable = validatedInstanceTable(targetType);
    const foreignKey = instance[viaProperty.datasource_column];
    const isArray = cardinalityIsArray(link.cardinality, "outbound");
    let target: InstanceRecord | undefined;

    if (foreignKey !== null && foreignKey !== undefined && targetTable) {
      const targetProperties = await typeProperties(targetType.id);
      const targetId = primaryKey(targetProperties);
      if (targetId && /^[a-z_][a-z0-9_]*$/.test(targetId.datasource_column)) {
        target = (await db
          .selectFrom(targetTable)
          .selectAll()
          .where(sql<boolean>`${sql.id(targetId.datasource_column)} = ${foreignKey}`)
          .executeTakeFirst()) as InstanceRecord | undefined;
      }
    }

    resolvedLinks[link.api_name] = {
      api_name: link.api_name,
      name: link.name,
      cardinality: link.cardinality,
      value: isArray ? (target ? [target] : []) : (target ?? null),
    };
  }

  for (const link of inboundLinks) {
    const [sourceType, viaProperty] = await Promise.all([
      db
        .withSchema(META_SCHEMA)
        .selectFrom("object_type")
        .selectAll()
        .where("id", "=", link.source_type_id)
        .executeTakeFirst(),
      db
        .withSchema(META_SCHEMA)
        .selectFrom("property")
        .selectAll()
        .where("id", "=", link.via_property_id)
        .executeTakeFirst(),
    ]);

    if (!sourceType || !viaProperty || viaProperty.object_type_id !== sourceType.id) continue;
    if (!/^[a-z_][a-z0-9_]*$/.test(viaProperty.datasource_column)) continue;

    const sourceTable = validatedInstanceTable(sourceType);
    const currentId = instance[idProperty.datasource_column];
    let sources: InstanceRecord[] = [];

    if (sourceTable && currentId !== undefined && currentId !== null) {
      sources = (await db
        .selectFrom(sourceTable)
        .selectAll()
        .where(sql<boolean>`${sql.id(viaProperty.datasource_column)} = ${currentId}`)
        .execute()) as InstanceRecord[];
    }

    const isArray = cardinalityIsArray(link.cardinality, "inbound");
    resolvedLinks[link.inverse_api_name] = {
      api_name: link.inverse_api_name,
      name: link.inverse_name,
      cardinality: link.cardinality,
      value: isArray ? sources : (sources[0] ?? null),
    };
  }

  return c.json({ type: objectType.api_name, data: instance, links: resolvedLinks });
});

objectRoutes.get("/:type/:id/audit", async (c) => {
  const typeApiName = c.req.param("type");
  const id = c.req.param("id");
  const entries = await db
    .withSchema(META_SCHEMA)
    .selectFrom("audit_log as audit")
    .leftJoin("action_type as action", "action.id", "audit.action_type_id")
    .select([
      "audit.action_api_name",
      "action.name as action_name",
      "audit.actor",
      "audit.params",
      "audit.result",
      "audit.created_at as timestamp",
    ])
    .where("audit.target_type_api_name", "=", typeApiName)
    .where("audit.target_id", "=", id)
    .orderBy("audit.created_at", "desc")
    .execute();

  return c.json({
    type: typeApiName,
    id,
    data: entries.map((entry) => ({
      action_name: entry.action_name ?? entry.action_api_name,
      actor: entry.actor,
      params: entry.params,
      result: entry.result,
      timestamp: entry.timestamp,
    })),
  });
});
