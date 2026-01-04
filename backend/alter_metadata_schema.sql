-- Add new columns for separated persistence
ALTER TABLE diagram_metadata 
ADD COLUMN IF NOT EXISTS sql_result TEXT DEFAULT '',
ADD COLUMN IF NOT EXISTS is_erd_dirty BOOLEAN DEFAULT TRUE,
ADD COLUMN IF NOT EXISTS is_sql_dirty BOOLEAN DEFAULT TRUE;

-- Migrate existing dirty state
UPDATE diagram_metadata 
SET is_erd_dirty = is_dirty, 
    is_sql_dirty = is_dirty;
