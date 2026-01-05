-- 1. Add the 'name' column (nullable initially)
ALTER TABLE diagram_metadata 
ADD COLUMN IF NOT EXISTS name TEXT;

-- 2. Populate 'name' with existing 'description' (migration)
--    We assume existing descriptions were actually names.
UPDATE diagram_metadata
SET name = description
WHERE name IS NULL;

-- 3. (Optional) Set a default for future rows or make it NOT NULL
--    For now, we'll leave it nullable to avoid breaking existing code immediately,
--    but ideally, we should enforce it later.
--    ALTER TABLE diagram_metadata ALTER COLUMN name SET NOT NULL;
