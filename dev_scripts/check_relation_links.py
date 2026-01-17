from supabase import create_client
import os
from dotenv import load_dotenv
import json

load_dotenv("backend/.env")

url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("VITE_SUPABASE_KEY")

if not url or not key:
    print("Error: Missing env vars")
    exit(1)

supabase = create_client(url, key)

try:
    print("=== Checking relation_links table ===")
    
    # Check if table exists and has data
    res = supabase.table("relation_links").select("*").execute()
    
    print(f"Found {len(res.data)} relation links:")
    for link in res.data:
        print(f"  Link ID: {link.get('id')}")
        print(f"    Relation ID: {link.get('relation_id')}")
        print(f"    Entity ID: {link.get('entity_id')}")
        print(f"    Edge Type: {link.get('edge_type', 'NOT SET')}")
        print()
    
    # Check if edge_type column exists
    if res.data and len(res.data) > 0:
        first_link = res.data[0]
        if 'edge_type' in first_link:
            print("✓ edge_type column exists")
        else:
            print("✗ edge_type column MISSING - need to update schema!")
    
except Exception as e:
    print(f"Error: {e}")
