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
    res = requests.get(f"{BASE_URL}/relations")
    for r in res.json():
        if r["id"] == relation_id:
            return r
    return None

def run_test():
    print("--- Starting Triangle Count Verification ---")
    
    # 1. Setup: 3 Entities, 1 Relation
    print("1. Creating Entities and Relation...")
    e1 = create_entity("E1", 100, 100)
    e2 = create_entity("E2", 300, 100)
    e3 = create_entity("E3", 500, 100)
    rel = create_relation("R", 300, 300)
    
    # 2. Add Keys
    create_attribute(e1["id"], "K1", is_key=True)
    create_attribute(e2["id"], "K2", is_key=True)
    create_attribute(e3["id"], "K3", is_key=True)
    
    # 3. Connect all with Triangle
    print("3. Connecting with Triangle Links...")
    l1 = create_relation_link(rel["id"], e1["id"], "triangle")
    l2 = create_relation_link(rel["id"], e2["id"], "triangle")
    l3 = create_relation_link(rel["id"], e3["id"], "triangle")
    
    time.sleep(1)
    
    # 4. Verify Configurations
    r_data = get_relation(rel["id"])
    configs = r_data.get("migrated_attributes", [])
    
    print(f"--- Found {len(configs)} configurations. Expected 3. ---")
    print(f"Configs: {json.dumps(configs, indent=2)}")
    
    if len(configs) == 3:
        print("[PASS] Correct number of configurations.")
    else:
        print("[FAIL] Incorrect number of configurations.")

if __name__ == "__main__":
    try:
        run_test()
    except Exception as e:
        print(f"Test failed with error: {e}")
