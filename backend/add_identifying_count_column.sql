-- Drop the boolean column if it exists (from previous step)
ALTER TABLE relations DROP COLUMN IF EXISTS is_identifying;

-- Add the integer count column
ALTER TABLE relations 
ADD COLUMN IF NOT EXISTS identifying_count INTEGER DEFAULT 0;
