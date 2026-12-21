BEGIN;

CREATE TABLE IF NOT EXISTS manufacturing.brewery (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  is_default BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE UNIQUE INDEX IF NOT EXISTS brewery_one_default_idx
  ON manufacturing.brewery (is_default)
  WHERE is_default;

ALTER TABLE manufacturing.tank
  ADD COLUMN IF NOT EXISTS brewery_id TEXT REFERENCES manufacturing.brewery(id);
ALTER TABLE manufacturing.line
  ADD COLUMN IF NOT EXISTS brewery_id TEXT REFERENCES manufacturing.brewery(id);

INSERT INTO manufacturing.brewery (id, name, is_default)
VALUES ('BRW-001', 'Original Brewery', TRUE)
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, is_default = TRUE;

UPDATE manufacturing.tank SET brewery_id = 'BRW-001' WHERE brewery_id IS NULL;
UPDATE manufacturing.line SET brewery_id = 'BRW-001' WHERE brewery_id IS NULL;
ALTER TABLE manufacturing.tank ALTER COLUMN brewery_id SET NOT NULL;
ALTER TABLE manufacturing.line ALTER COLUMN brewery_id SET NOT NULL;

INSERT INTO manufacturing.object_type (api_name, name, description, "schema", datasource_table)
VALUES ('brewery', 'Brewery', 'Brewery site that owns tanks and bottling lines', 'manufacturing', 'brewery')
ON CONFLICT (api_name) DO UPDATE SET
  name = EXCLUDED.name,
  description = EXCLUDED.description,
  "schema" = EXCLUDED."schema",
  datasource_table = EXCLUDED.datasource_table;

INSERT INTO manufacturing.property (object_type_id, api_name, name, data_type, required, is_title, is_primary_key, datasource_column)
SELECT ot.id, p.api_name, p.name, p.data_type, p.required, p.is_title, p.is_primary_key, p.datasource_column
FROM (VALUES
  ('brewery', 'id', 'ID', 'string', TRUE, FALSE, TRUE, 'id'),
  ('brewery', 'name', 'Name', 'string', TRUE, TRUE, FALSE, 'name'),
  ('brewery', 'isDefault', 'Default Brewery', 'boolean', TRUE, FALSE, FALSE, 'is_default'),
  ('tank', 'breweryId', 'Brewery', 'string', TRUE, FALSE, FALSE, 'brewery_id'),
  ('line', 'breweryId', 'Brewery', 'string', TRUE, FALSE, FALSE, 'brewery_id')
) AS p(type_api_name, api_name, name, data_type, required, is_title, is_primary_key, datasource_column)
JOIN manufacturing.object_type AS ot ON ot.api_name = p.type_api_name
ON CONFLICT (object_type_id, api_name) DO UPDATE SET
  name = EXCLUDED.name,
  data_type = EXCLUDED.data_type,
  required = EXCLUDED.required,
  is_title = EXCLUDED.is_title,
  is_primary_key = EXCLUDED.is_primary_key,
  datasource_column = EXCLUDED.datasource_column;

INSERT INTO manufacturing.link (api_name, name, inverse_api_name, inverse_name, source_type_id, target_type_id, via_property_id, cardinality)
SELECT l.api_name, l.name, l.inverse_api_name, l.inverse_name, source.id, target.id, property.id, 'many_to_one'
FROM (VALUES
  ('tank', 'brewery', 'Brewery', 'tanks', 'Tanks', 'breweryId'),
  ('line', 'brewery', 'Brewery', 'lines', 'Lines', 'breweryId')
) AS l(source_api_name, api_name, name, inverse_api_name, inverse_name, property_api_name)
JOIN manufacturing.object_type AS source ON source.api_name = l.source_api_name
JOIN manufacturing.object_type AS target ON target.api_name = 'brewery'
JOIN manufacturing.property AS property ON property.object_type_id = source.id AND property.api_name = l.property_api_name
WHERE NOT EXISTS (
  SELECT 1 FROM manufacturing.link AS existing
  WHERE existing.source_type_id = source.id AND existing.api_name = l.api_name
);

COMMIT;
