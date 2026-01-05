-- Add preview_image column to diagram_metadata table
-- This column stores the filename of the preview thumbnail image

ALTER TABLE diagram_metadata 
ADD COLUMN IF NOT EXISTS preview_image TEXT;

-- No default value needed - NULL indicates no preview exists yet
