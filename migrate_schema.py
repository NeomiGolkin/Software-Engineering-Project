from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv("backend/.env")

url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("VITE_SUPABASE_KEY")

if not url or not key:
    print("Error: Missing env vars")
    exit(1)

supabase = create_client(url, key)

print("=== Updating Database Schema ===\n")

try:
    # Check current schema
    print("1. Checking current relation_links...")
    res = supabase.table("relation_links").select("*").limit(1).execute()
    
    if res.data and len(res.data) > 0:
        print(f"   Current columns: {list(res.data[0].keys())}")
        if 'edge_type' in res.data[0]:
            print("   ✓ edge_type column already exists!")
        else:
            print("   ✗ edge_type column missing")
    else:
        print("   No data in table yet")
    
    print("\n2. You need to run this SQL in your Supabase SQL Editor:")
    print("-" * 60)
    print("""
-- Add edge_type column to relation_links table if it doesn't exist
ALTER TABLE relation_links 
ADD COLUMN IF NOT EXISTS edge_type TEXT DEFAULT 'regular' 
CHECK (edge_type IN ('regular', 'triangle', 'circular'));

-- Create special_attributes table if it doesn't exist
CREATE TABLE IF NOT EXISTS special_attributes (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
  original_attribute_id UUID REFERENCES attributes(id) ON DELETE CASCADE,
  original_attribute_name TEXT NOT NULL,
  source_entity_id UUID REFERENCES entities(id) ON DELETE CASCADE NOT NULL,
  current_entity_id UUID REFERENCES entities(id) ON DELETE CASCADE NOT NULL,
  relation_link_id UUID NOT NULL
);

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_special_attributes_relation_link 
  ON special_attributes(relation_link_id);
""")
    print("-" * 60)
    print("\n3. After running the SQL, verify with:")
    print("   python check_relation_links.py")
    
except Exception as e:
    print(f"Error: {e}")
