-- Add is_valid column to diagram_metadata table
ALTER TABLE diagram_metadata 
ADD COLUMN is_valid boolean DEFAULT false;
