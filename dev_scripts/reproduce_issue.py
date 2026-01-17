import os
from supabase import create_client
from dotenv import load_dotenv
import logic
import main # To ensure env is loaded and client is ready if needed, though we use logic's client mostly

# Load env
load_dotenv()
url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("VITE_SUPABASE_KEY")
supabase = create_client(url, key)

def reproduce():
    print("--- 1. Cleaning up test data ---")
    # Clean up (Optional: dangerous if running on prod, assume this is dev)
    # Ideally checking against specific test entity names
    
    print("--- 2. creating entities ---")
    ent_a = supabase.table("entities").insert({"name": "TestA", "x": 0, "y": 0}).execute().data[0]
    ent_b = supabase.table("entities").insert({"name": "TestB", "x": 100, "y": 0}).execute().data[0]
    
    print("--- 3. adding attributes (B has composite key) ---")
    # A has A1
    supabase.table("attributes").insert({"entity_id": ent_a["id"], "name": "A1", "is_key": True, "x":0, "y":0}).execute()
    
    # B has B1, B2 (Composite Key)
    k1 = supabase.table("attributes").insert({"entity_id": ent_b["id"], "name": "B1", "is_key": True, "x":0, "y":0}).execute().data[0]
    k2 = supabase.table("attributes").insert({"entity_id": ent_b["id"], "name": "B2", "is_key": True, "x":0, "y":0}).execute().data[0]
    
    print("--- 4. creating relation (Circle-Circle) ---")
    rel = supabase.table("relations").insert({"name": "RelAB", "type": "weak", "x": 50, "y": 0, "is_weak": False}).execute().data[0]
    
    # Link A (Circle)
    l1 = supabase.table("relation_links").insert({"relation_id": rel["id"], "entity_id": ent_a["id"], "link_type": "circle"}).execute().data[0]
    # Link B (Circle)
    l2 = supabase.table("relation_links").insert({"relation_id": rel["id"], "entity_id": ent_b["id"], "link_type": "circle"}).execute().data[0]
    
    print("--- 5. Triggering sync logic (calling internal function via API not possible easily, relying on main.py's side effects if we hit endpoints) ---")
    # We can't call main.sync_circle_logic directly cleanly due to imports, but we can call it if we import main.
    # We imported main.
    print("Running sync_circle_logic...")
    main.sync_circle_logic(rel["id"])
    
    print("--- 6. Checking special_attributes table ---")
    specials = supabase.table("special_attributes").select("*").eq("current_entity_id", ent_a["id"]).execute().data
    print(f"Special Attributes for A (Expect B1 and B2, so 2 rows): Found {len(specials)}")
    for s in specials:
        print(f" - {s}")
        
    specs_b = supabase.table("special_attributes").select("*").eq("current_entity_id", ent_b["id"]).execute().data
    print(f"Special Attributes for B (Expect 0 or 2 if chosen): Found {len(specs_b)}")

    print("--- 7. Checking DSD Logic output ---")
    output = logic.generate_erd_description()
    print("DSD Output:")
    print(output)
    
    # Cleanup
    # supabase.table("entities").delete().in_("id", [ent_a["id"], ent_b["id"]]).execute()
    # supabase.table("relations").delete().eq("id", rel["id"]).execute()

if __name__ == "__main__":
    try:
        reproduce()
    except Exception as e:
        print(e)
