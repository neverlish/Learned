-- Allow reusing a category name after soft deletion while preserving
-- uniqueness among active categories for each user.
DROP INDEX "idx_categories_user_name";
CREATE INDEX "idx_categories_user_name" ON "categories"("user_id", "name");
CREATE UNIQUE INDEX "idx_categories_user_name_active"
  ON "categories"("user_id", "name") WHERE "deleted_at" IS NULL;
