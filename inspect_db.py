
import os
from supabase import create_client
from dotenv import load_dotenv

load_dotenv(dotenv_path="backend/.env")
url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("VITE_SUPABASE_KEY")
supabase = create_client(url, key)

# Get last created project
proj = supabase.table("diagram_metadata").select("*").order("created_at", desc=True).limit(1).execute()
if not proj.data:
    print("No project found")
    exit()

diagram_id = proj.data[0]['id']
print(f"Analyzing Diagram: {proj.data[0]['name']} ({diagram_id})")

# Entities
ents = supabase.table("entities").select("*").eq("diagram_id", diagram_id).execute()
print("\nEntities:")
for e in ents.data:
    print(f"  {e['name']} ({e['id']})")

# Attributes
attrs = supabase.table("attributes").select("*").eq("diagram_id", diagram_id).execute()
print("\nAttributes:")
for a in attrs.data:
    print(f"  {a['name']} (is_key={a['is_key']}, entity_id={a['entity_id']})")

# Relations
rels = supabase.table("relations").select("*").eq("diagram_id", diagram_id).execute()
print("\nRelations:")
for r in rels.data:
    print(f"  {r['name']} (migrated_attributes={r['migrated_attributes']})")

# Relation Links
links = supabase.table("relation_links").select("*").eq("diagram_id", diagram_id).execute()
print("\nLinks:")
for l in links.data:
    print(f"  ID={l['id']}, Ent={l['entity_id']}, Type={l['link_type']}")

# Special Attributes
special = supabase.table("special_attributes").select("*").eq("diagram_id", diagram_id).execute()
print("\nSpecial Attributes:")
for s in special.data:
    print(f"  OrigAttr={s['original_attribute_id']}, SourceEnt={s['source_entity_id']}, CurrentEnt={s['current_entity_id']}")
