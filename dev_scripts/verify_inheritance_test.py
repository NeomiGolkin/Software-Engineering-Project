from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()

url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("VITE_SUPABASE_KEY")

if not url or not key:
    print("Error: Missing credentials")
    exit(1)

supabase = create_client(url, key)

print("--- Verifying Inheritance Test State ---")

# 1. Find the Diagram
diagram_name = "Inheritance" # Search keyword
print(f"Searching for diagram containing '{diagram_name}'...")
res = supabase.table("diagram_metadata").select("*").ilike("name", f"%{diagram_name}%").execute()
diagrams = res.data

if not diagrams:
    print("No diagram found with 'Inheritance' in the name.")
    # List recent 5
    print("Recent diagrams:")
    recent = supabase.table("diagram_metadata").select("id, name, updated_at").order("updated_at", desc=True).limit(5).execute()
    for d in recent.data:
        print(f"- {d['name']} ({d['id']})")
    exit(0)

diagram = diagrams[0]
diagram_id = diagram['id']
print(f"Found diagram: {diagram['name']} ({diagram_id})")

# 2. Check Entities
print("\nChecking Entities...")
entities_res = supabase.table("entities").select("*").eq("diagram_id", diagram_id).execute()
entities = entities_res.data
entity_names = {e['name']: e for e in entities}

person = entity_names.get('Person')
student = entity_names.get('Student')

if person:
    print(f"[PASS] Entity 'Person' found. (ID: {person['id']})")
else:
    print("[FAIL] Entity 'Person' NOT found.")

if student:
    print(f"[PASS] Entity 'Student' found. (ID: {student['id']})")
else:
    print("[FAIL] Entity 'Student' NOT found.")

# 3. Check Relations (Inheritance)
print("\nChecking Relations...")
relations_res = supabase.table("relations").select("*").eq("diagram_id", diagram_id).execute()
relations = relations_res.data
inheritance_rels = [r for r in relations if r['type'] == 'inheritance']

if inheritance_rels:
    print(f"[PASS] Found {len(inheritance_rels)} Inheritance relation(s).")
    for ir in inheritance_rels:
        print(f"  - ID: {ir['id']}, Name: {ir['name']}")
        
        # Check connections
        links_res = supabase.table("relation_links").select("*").eq("relation_id", ir['id']).execute()
        links = links_res.data
        parent_link = next((l for l in links if l['link_type'] == 'dashed'), None)
        child_links = [l for l in links if l['link_type'] == 'solid']
        
        if parent_link:
             # Get parent name
             parent_ent = next((e for e in entities if e['id'] == parent_link['entity_id']), None)
             p_name = parent_ent['name'] if parent_ent else "Unknown"
             print(f"    - Parent: {p_name} (Dashed Link)")
        else:
             print("    - [FAIL] No Parent (Dashed Link) found.")

        if child_links:
             children_names = []
             for cl in child_links:
                 c_ent = next((e for e in entities if e['id'] == cl['entity_id']), None)
                 if c_ent: children_names.append(c_ent['name'])
             print(f"    - Children: {', '.join(children_names)} (Solid Links)")
        else:
             print("    - [FAIL] No Children (Solid Links) found.")

else:
    print("[FAIL] No Inheritance relation found.")

# 4. Check Attributes (Inheritance propagation)
print("\nChecking Attributes...")
if student:
    attrs_res = supabase.table("attributes").select("*").eq("entity_id", student['id']).execute()
    attrs = attrs_res.data
    print(f"Attributes for Student ({len(attrs)}):")
    found_inherited = False
    for a in attrs:
        origin_msg = ""
        if a.get('origin_entity_id'):
            origin_ent = next((e for e in entities if e['id'] == a['origin_entity_id']), None)
            o_name = origin_ent['name'] if origin_ent else a['origin_entity_id']
            origin_msg = f"(Inherited from {o_name})"
            found_inherited = True
        
        print(f"  - {a['name']} {origin_msg}")
    
    if found_inherited:
        print("[PASS] properties successfully inherited.")
    else:
        print("[WARN] No inherited properties found on Student (Check if Person has keys).")

if person:
    attrs_res = supabase.table("attributes").select("*").eq("entity_id", person['id']).execute()
    attrs = attrs_res.data
    has_key = any(a['is_key'] for a in attrs)
    if has_key:
         print(f"[PASS] Person has key attributes.")
    else:
         print(f"[FAIL] Person has NO key attributes (Nothing to inherit).")

print("\n--- Verification Complete ---")
