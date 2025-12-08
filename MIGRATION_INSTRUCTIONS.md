# SQL Migration Script

## Problem Identified

The `relation_links` table in your Supabase database does not have the `edge_type` column.

Current columns: `['id', 'relation_id', 'entity_id']`

## Solution

Run the following SQL in your Supabase SQL Editor:

```sql
-- Add edge_type column to relation_links table
ALTER TABLE relation_links 
ADD COLUMN IF NOT EXISTS edge_type TEXT DEFAULT 'regular' 
CHECK (edge_type IN ('regular', 'triangle', 'circular'));

-- Create special_attributes table
CREATE TABLE IF NOT EXISTS special_attributes (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
  original_attribute_id UUID REFERENCES attributes(id) ON DELETE CASCADE,
  original_attribute_name TEXT NOT NULL,
  source_entity_id UUID REFERENCES entities(id) ON DELETE CASCADE NOT NULL,
  current_entity_id UUID REFERENCES entities(id) ON DELETE CASCADE NOT NULL,
  relation_link_id UUID NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_special_attributes_relation_link 
  ON special_attributes(relation_link_id);
```

## Steps

1. Open your Supabase Dashboard
2. Go to SQL Editor
3. Copy and paste the SQL above
4. Click "Run"
5. Verify by running: `python check_relation_links.py`
6. Refresh your browser (F5)
7. Try clicking on edges again

After this, the edge type cycling should work correctly!
