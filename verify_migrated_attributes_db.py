
import os
import time
from dotenv import load_dotenv, find_dotenv
from supabase import create_client, Client

load_dotenv(find_dotenv("../backend/.env"))

SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
SUPABASE_KEY = os.getenv("VITE_SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("Error: Supabase credentials not found.")
    exit(1)

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def verify_migrated_sync():
    print("--- Starting Verification: Migrated Attributes Sync ---")
    
    # 1. Create Diagram
    diag = supabase.table("diagram_metadata").insert({"name": "SyncTest"}).execute().data[0]
    diagram_id = diag["id"]
    print(f"Created Diagram: {diagram_id}")
    
    try:
        # 2. Create Entity
        ent = supabase.table("entities").insert({
            "name": "E1",
            "x": 0, "y": 0,
            "diagram_id": diagram_id
        }).execute().data[0]
        print(f"Created Entity: {ent['id']}")
        
        # 3. Add Key Attribute
        attr = supabase.table("attributes").insert({
            "entity_id": ent["id"],
            "name": "K1",
            "is_key": True,
            "x": 0, "y": 0,
            "diagram_id": diagram_id
        }).execute().data[0]
        print(f"Created Key Attribute: {attr['id']}")
        
        # 4. Create Relation
        rel = supabase.table("relations").insert({
            "name": "R1",
            "x": 100, "y": 0,
            "diagram_id": diagram_id
        }).execute().data[0]
        print(f"Created Relation: {rel['id']}")
        
        # 5. Link them
        print("Linking R1 <-> E1 (Solid)...")
        link = supabase.table("relation_links").insert({
            "relation_id": rel["id"],
            "entity_id": ent["id"],
            "link_type": "solid",
            "diagram_id": diagram_id
        }).execute().data[0]
        # Note: The backend endpoint handles the recalculate. 
        # But here we are using supabase-py DIRECTLY.
        # Direct DB calls DO NOT trigger the Python backend logic.
        # We must call the backend API to trigger logic.
        
        print("FAIL: Cannot verify logic using direct DB calls because logic is in Python backend.")
        print("Switching to requests to call endpoints.")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        # Cleanup
        # supabase.table("diagram_metadata").delete().eq("id", diagram_id).execute()
        # print("Cleanup done.")
        pass

if __name__ == "__main__":
    verify_migrated_sync()
