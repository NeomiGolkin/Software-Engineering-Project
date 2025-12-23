import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def create_entity(name, x, y):
    res = requests.post(f"{BASE_URL}/entities", json={"name": name, "x": x, "y": y})
    res.raise_for_status()
    return res.json()

def create_attribute(entity_id, name, is_key=False):
    res = requests.post(f"{BASE_URL}/attributes", json={
        "entity_id": entity_id,
        "name": name,
        "is_key": is_key,
        "x": 0, "y": 0
    })
    res.raise_for_status()
    return res.json()

def create_relation(name, x, y):
    res = requests.post(f"{BASE_URL}/relation-nodes", json={"name": name, "x": x, "y": y})
    res.raise_for_status()
    return res.json()

def create_link(relation_id, entity_id, link_type="solid"):
    res = requests.post(f"{BASE_URL}/relation-links", json={
        "relation_id": relation_id,
        "entity_id": entity_id,
        "link_type": link_type
    })
    res.raise_for_status()
    return res.json()

def get_relation(relation_id):
    res = requests.get(f"{BASE_URL}/relation-nodes")
    res.raise_for_status()
    for r in res.json():
        if r["id"] == relation_id:
            return r
    return None

def test_triangle_logic():
    print("--- Starting Triangle Logic Test ---")
    
    # Clean slate
    requests.delete(f"{BASE_URL}/entities")
    
    # 1. Create Entities A, B, C
    ent_a = create_entity("A", 0, 0)
    ent_b = create_entity("B", 100, 0)
    ent_c = create_entity("C", 200, 0)
    
    # 2. Add Keys
    create_attribute(ent_a["id"], "id_a", is_key=True)
    create_attribute(ent_b["id"], "id_b", is_key=True)
    create_attribute(ent_c["id"], "id_c", is_key=True)
    
    # 3. Create Relation R
    rel = create_relation("R", 100, 100)
    
    # Test Case 1: Single Triangle (A -> R)
    # A is Triangle (Not Key), B is Solid (Key)
    print("\n[Test 1] Single Triangle (A=Triangle, B=Solid)")
    create_link(rel["id"], ent_a["id"], "triangle")
    create_link(rel["id"], ent_b["id"], "solid")
    
    r_data = get_relation(rel["id"])
    configs = r_data["migrated_attributes"]
    print(f"Configs count: {len(configs)}")
    if len(configs) == 1:
        c = configs[0]
        a_key = next((x for x in c if x["source_entity_name"] == "A"), None)
        b_key = next((x for x in c if x["source_entity_name"] == "B"), None)
        print(f"A is_key: {a_key['is_key']}")
        print(f"B is_key: {b_key['is_key']}")
        if not a_key['is_key'] and b_key['is_key']:
            print("PASS: Single Triangle logic correct.")
        else:
            print("FAIL: Single Triangle logic incorrect.")
    else:
        print(f"FAIL: Expected 1 config, got {len(configs)}")

    # Test Case 2: Multiple Triangles (A=Triangle, B=Triangle)
    # Reset links
    requests.delete(f"{BASE_URL}/relation-links")
    print("\n[Test 2] Multiple Triangles (A=Triangle, B=Triangle)")
    create_link(rel["id"], ent_a["id"], "triangle")
    create_link(rel["id"], ent_b["id"], "triangle")
    
    r_data = get_relation(rel["id"])
    configs = r_data["migrated_attributes"]
    print(f"Configs count: {len(configs)}")
    
    if len(configs) == 2:
        # Check Config 1
        c1 = configs[0]
        a1 = next((x for x in c1 if x["source_entity_name"] == "A"), None)
        b1 = next((x for x in c1 if x["source_entity_name"] == "B"), None)
        print(f"Config 1: A={a1['is_key']}, B={b1['is_key']}")
        
        # Check Config 2
        c2 = configs[1]
        a2 = next((x for x in c2 if x["source_entity_name"] == "A"), None)
        b2 = next((x for x in c2 if x["source_entity_name"] == "B"), None)
        print(f"Config 2: A={a2['is_key']}, B={b2['is_key']}")
        
        # Verify mutual exclusivity
        if (a1['is_key'] != b1['is_key']) and (a2['is_key'] != b2['is_key']) and (a1['is_key'] != a2['is_key']):
             print("PASS: Multiple Triangle logic correct (Mutually Exclusive).")
        else:
             print("FAIL: Configs are not mutually exclusive or incorrect.")

    else:
        print(f"FAIL: Expected 2 configs, got {len(configs)}")

if __name__ == "__main__":
    try:
        test_triangle_logic()
    except Exception as e:
        print(f"Error: {e}")
