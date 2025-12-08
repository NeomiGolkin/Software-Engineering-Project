import requests
import json
import time

BASE_URL = "http://localhost:8000"

def run_test():
    print("--- Starting Reproduction Test ---")
    
    # 1. Create Entity
    print("Creating Entity...")
    ent = requests.post(f"{BASE_URL}/entities", json={"name": "TestEntity", "x": 0, "y": 0}).json()
    ent_id = ent["id"]
    print(f"Entity Created: {ent_id}")
    
    # 2. Create Relation
    print("Creating Relation...")
    rel = requests.post(f"{BASE_URL}/relation-nodes", json={"name": "TestRel", "x": 100, "y": 0}).json()
    rel_id = rel["id"]
    print(f"Relation Created: {rel_id}")
    
    # 3. Link them
    print("Linking...")
    requests.post(f"{BASE_URL}/relation-links", json={"relation_id": rel_id, "entity_id": ent_id})
    
    # 4. Add Attribute (Not Key)
    print("Adding Attribute...")
    attr = requests.post(f"{BASE_URL}/attributes", json={
        "entity_id": ent_id, "name": "TestAttr", "is_key": False, "x": 0, "y": 0
    }).json()
    attr_id = attr["id"]
    
    # 5. Check Relation Metadata (Should be empty)
    rel_check = requests.get(f"{BASE_URL}/relation-nodes").json()
    target_rel = next(r for r in rel_check if r["id"] == rel_id)
    print(f"Initial Migrated: {target_rel['migrated_attributes']}")
    
    # 6. Toggle Key to TRUE
    print("Toggling Key to TRUE...")
    attr["is_key"] = True
    requests.put(f"{BASE_URL}/attributes/{attr_id}", json=attr)
    
    # Wait a bit for async (though it's sync)
    time.sleep(1)
    
    # 7. Check Relation Metadata (Should have key)
    rel_check = requests.get(f"{BASE_URL}/relation-nodes").json()
    target_rel = next(r for r in rel_check if r["id"] == rel_id)
    migrated = target_rel['migrated_attributes']
    print(f"Migrated after TRUE: {migrated}")
    
    if not migrated:
        print("FAIL: Key not found in relation!")
    else:
        print("PASS: Key found.")
        
    # 8. Toggle Key to FALSE
    print("Toggling Key to FALSE...")
    attr["is_key"] = False
    requests.put(f"{BASE_URL}/attributes/{attr_id}", json=attr)
    
    time.sleep(1)
    
    # 9. Check Relation Metadata (Should be empty)
    rel_check = requests.get(f"{BASE_URL}/relation-nodes").json()
    target_rel = next(r for r in rel_check if r["id"] == rel_id)
    migrated = target_rel['migrated_attributes']
    print(f"Migrated after FALSE: {migrated}")
    
    if migrated:
        print("FAIL: Key still present!")
    else:
        print("PASS: Key removed.")

    # Cleanup
    # requests.delete(f"{BASE_URL}/entities") # Optional

if __name__ == "__main__":
    try:
        run_test()
    except Exception as e:
        print(f"Error: {e}")
