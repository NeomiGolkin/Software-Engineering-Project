import requests
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def create_entity(name, x, y):
    res = requests.post(f"{BASE_URL}/entities", json={"name": name, "x": x, "y": y, "type": "entity"})
    return res.json()

def create_attribute(entity_id, name, is_key=False):
    res = requests.post(f"{BASE_URL}/attributes", json={"entity_id": entity_id, "name": name, "type": "string", "is_key": is_key})
    return res.json()

def create_relation(name, x, y):
    res = requests.post(f"{BASE_URL}/relations", json={"name": name, "x": x, "y": y})
    return res.json()

def create_relation_link(relation_id, entity_id, link_type="solid"):
    res = requests.post(f"{BASE_URL}/relation-links", json={"relation_id": relation_id, "entity_id": entity_id, "link_type": link_type})
    return res.json()

def update_link_type(link_id, relation_id, entity_id, new_type):
    res = requests.put(f"{BASE_URL}/relation-links/{link_id}", json={"relation_id": relation_id, "entity_id": entity_id, "link_type": new_type})
    return res.json()

def get_relation(relation_id):
    # Fetch relation details (we might need to fetch all and filter)
    res = requests.get(f"{BASE_URL}/relations")
    for r in res.json():
        if r["id"] == relation_id:
            return r
    return None

def get_attributes(entity_id):
    res = requests.get(f"{BASE_URL}/attributes")
    return [a for a in res.json() if a["entity_id"] == entity_id]

def run_test():
    print("--- Starting Circle Logic Verification ---")
    
    # 1. Setup: Entity A (Source), Entity B (Target), Relation R
    print("1. Creating Entities and Relation...")
    ent_a = create_entity("EntityA", 100, 100)
    ent_b = create_entity("EntityB", 300, 100)
    rel_r = create_relation("RelationR", 200, 100)
    
    # 2. Add Keys and Attributes
    print("2. Adding Attributes...")
    create_attribute(ent_a["id"], "KeyA", is_key=True)
    create_attribute(ent_b["id"], "KeyB", is_key=True)
    
    # Add attribute to Relation R
    attr_r = create_attribute(rel_r["id"], "AttrR", is_key=False)
    print(f"   Created Relation Attribute: {attr_r['id']} on Entity {attr_r['entity_id']}")

    # 3. Connect them (initially solid)
    print("3. Connecting with Solid Links...")
    link_a = create_relation_link(rel_r["id"], ent_a["id"], "solid")
    link_b = create_relation_link(rel_r["id"], ent_b["id"], "solid")
    
    # Verify initial state
    r_attrs = get_attributes(rel_r["id"])
    print(f"   Initial Relation Attributes count: {len(r_attrs)} (Expected 1)")
    if len(r_attrs) != 1:
        print("   [FAIL] Relation should have 1 attribute initially.")
        return

    # 4. Change Link B to Circle (A -> B(Circle))
    # This means B is absorbed into A.
    print("4. Changing Link B to Circle...")
    update_link_type(link_b["id"], rel_r["id"], ent_b["id"], "circle")
    
    time.sleep(1) # Wait for async processing if any (though it's sync in backend)
    
    # 5. Verify Migration
    print("5. Verifying Migration...")
    
    # A. Check special_attributes (B's key should be there, linked to A)
    # We can't query special_attributes directly via API (unless I add endpoint), 
    # but we can infer success if Relation Attributes moved.
    # Actually, I can't check special_attributes easily without DB access or new endpoint.
    # I'll rely on the Relation Attribute movement which is visible via API.
    
    # B. Check Relation Attribute moved to A
    a_attrs = get_attributes(ent_a["id"])
    found_attr_r = any(a["id"] == attr_r["id"] for a in a_attrs)
    print(f"   Relation Attribute moved to Entity A? {found_attr_r}")
    
    if not found_attr_r:
        print("   [FAIL] Relation attribute did NOT move to Entity A.")
        # Debug: where is it?
        curr_attr_r = [a for a in get_attributes(rel_r["id"]) if a["id"] == attr_r["id"]]
        if curr_attr_r:
            print(f"   It is still on Relation R.")
    else:
        print("   [PASS] Relation attribute successfully moved to Entity A.")

    # 6. Revert to Solid
    print("6. Reverting Link B to Solid...")
    update_link_type(link_b["id"], rel_r["id"], ent_b["id"], "solid")
    
    time.sleep(1)
    
    # 7. Verify Reversibility
    print("7. Verifying Reversibility...")
    r_attrs_after = get_attributes(rel_r["id"])
    found_back = any(a["id"] == attr_r["id"] for a in r_attrs_after)
    print(f"   Relation Attribute returned to Relation R? {found_back}")
    
    if found_back:
        print("   [PASS] Reversibility works.")
    else:
        print("   [FAIL] Relation attribute did NOT return to Relation R.")

if __name__ == "__main__":
    try:
        run_test()
    except Exception as e:
        print(f"Test failed with error: {e}")
