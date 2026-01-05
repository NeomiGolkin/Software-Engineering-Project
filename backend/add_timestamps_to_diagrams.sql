-- Add created_at and updated_at columns
ALTER TABLE diagram_metadata 
ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger to execute the function on update
DROP TRIGGER IF EXISTS update_diagram_metadata_updated_at ON diagram_metadata;

CREATE TRIGGER update_diagram_metadata_updated_at
BEFORE UPDATE ON diagram_metadata
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();
