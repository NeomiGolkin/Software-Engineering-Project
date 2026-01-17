from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv("backend/.env")
url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("VITE_SUPABASE_KEY")
supabase = create_client(url, key)

PROJECT_NAME = "SQL Conversion Proj"
EMAIL = "test@gmail.com"

# Get User
user_res = supabase.table("users").select("id").eq("email", EMAIL).single().execute()
user_id = user_res.data["id"]

# Get Diagram
diag_res = supabase.table("diagram_metadata").select("id").eq("user_id", user_id).eq("name", PROJECT_NAME).order("created_at", desc=True).limit(1).execute()
if not diag_res.data:
    print("No diagram found!")
    exit(1)

diag_id = diag_res.data[0]["id"]
print(f"Diagram ID: {diag_id}")

# Check Entities
ents = supabase.table("entities").select("*").eq("diagram_id", diag_id).execute()
print(f"Entities: {[(e['name'], e['id']) for e in ents.data]}")

# Check Attributes
attrs = supabase.table("attributes").select("*").eq("diagram_id", diag_id).execute()
print(f"Attributes: {[(a['name'], a['entity_id'], a['is_key']) for a in attrs.data if a['is_key']]}")

# Check Relations
rels = supabase.table("relations").select("*").eq("diagram_id", diag_id).execute()
print(f"Relations: {[(r['name'], r['id'], r['migrated_attributes']) for r in rels.data]}")

# Check Links
links = supabase.table("relation_links").select("*").eq("diagram_id", diag_id).execute()
print(f"Links: {[(l['relation_id'], l['entity_id'], l['link_type']) for l in links.data]}")
