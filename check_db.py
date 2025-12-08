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
    # Try to insert a dummy record with the new columns to see if it fails
    # Or just select and see keys if data exists.
    # Better: Insert and delete.
    
    print("Checking database schema...")
    
    # We'll try to select. If columns don't exist, Supabase might not return them if empty, 
    # or might error if we explicitly select them? 
    # Supabase select('*') returns all columns.
    
    res = supabase.table("relation_nodes").select("*").limit(1).execute()
    
    if res.data:
        row = res.data[0]
        print(f"Columns found: {list(row.keys())}")
        
        missing = []
        if "connected_keys" not in row:
            missing.append("connected_keys")
        if "attribute_count" not in row:
            missing.append("attribute_count")
            
        if missing:
            print(f"MISSING COLUMNS: {missing}")
        else:
            print("All columns present!")
    else:
        # Table empty, try to insert dummy
        dummy = {
            "name": "SchemaCheck",
            "x": 0,
            "y": 0,
            "connected_keys": [],
            "attribute_count": 0
        }
        try:
            insert_res = supabase.table("relation_nodes").insert(dummy).execute()
            print("Insert successful! Columns exist.")
            # Cleanup
            if insert_res.data:
                supabase.table("relation_nodes").delete().eq("id", insert_res.data[0]['id']).execute()
        except Exception as e:
            print(f"Insert failed. Likely missing columns. Error: {e}")

except Exception as e:
    print(f"Error connecting or checking: {e}")
