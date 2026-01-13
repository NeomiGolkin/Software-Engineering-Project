
import os
from dotenv import load_dotenv, find_dotenv
from supabase import create_client, Client
import json

load_dotenv(find_dotenv("backend/.env"))

SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
SUPABASE_KEY = os.getenv("VITE_SUPABASE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

EMAIL = "test@gmail.com"
PROJECT_NAME = "University_Model"

def debug_state():
    print(f"--- Debugging State for {PROJECT_NAME} ---")
    
    # Get User
    user_res = supabase.table("users").select("id").eq("email", EMAIL).execute()
    if not user_res.data:
        print("User not found")
        return
    uid = user_res.data[0]['id']
    
    # Get Diagram
    diag_res = supabase.table("diagram_metadata").select("id").eq("user_id", uid).eq("name", PROJECT_NAME).execute()
    if not diag_res.data:
        print("Diagram not found")
        return
    diagram_id = diag_res.data[0]['id']
    print(f"Diagram ID: {diagram_id}")
    
    # Entities
    ents = supabase.table("entities").select("*").eq("diagram_id", diagram_id).execute()
    print(f"\nEntities ({len(ents.data)}):")
    for e in ents.data:
        print(f" - {e['name']} ({e['id']})")
        
    # Attributes
    attrs = supabase.table("attributes").select("*").eq("diagram_id", diagram_id).execute()
    print(f"\nAttributes ({len(attrs.data)}):")
    for a in attrs.data:
        print(f" - {a['name']} (Key: {a['is_key']}) -> Entity: {a['entity_id']}")
        
    # Relations
    rels = supabase.table("relations").select("*").eq("diagram_id", diagram_id).execute()
    print(f"\nRelations ({len(rels.data)}):")
    for r in rels.data:
        print(f" - {r['name']} ({r['id']})")
        print(f"   Migrated: {json.dumps(r['migrated_attributes'], indent=2)}")
        
    # Links
    links = supabase.table("relation_links").select("*").eq("diagram_id", diagram_id).execute()
    print(f"\nLinks ({len(links.data)}):")
    for l in links.data:
        print(f" - Rel: {l['relation_id']} <-> Ent: {l['entity_id']} (Type: {l['link_type']})")

if __name__ == "__main__":
    debug_state()
