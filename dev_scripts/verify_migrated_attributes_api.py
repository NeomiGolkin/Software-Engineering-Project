import requests
import json
import time

BASE_URL = "http://localhost:8000"

def verify_api():
    print("--- Starting API Verification ---")
    
    # 1. Create Diagram
    res = requests.post(f"{BASE_URL}/diagrams", json={"name": "ApiTest", "description": "test"})
    if res.status_code != 200:
        print(f"Failed to create diagram: {res.text}")
        return
    diagram_id = res.json()["id"]
    print(f"Diagram: {diagram_id}")
    
    try:
        # 2. Create Entity
        res = requests.post(f"{BASE_URL}/entities", json={
            "name": "E1", "x": 0, "y": 0, "diagram_id": diagram_id, "is_weak": False
        })
        ent_id = res.json()["id"]
        print(f"Entity: {ent_id}")
        
        # 3. Create Attribute
        # Need to find the route for attribute creation. 
        # Typically POST /attributes
        res = requests.post(f"{BASE_URL}/attributes", json={
            "entity_id": ent_id,
            "name": "K1",
            "is_key": True,
            "x": 0, "y": 0,
            "diagram_id": diagram_id
        })
        if res.status_code != 200:
            print(f"Failed to create attribute: {res.text}")
            return
        attr_id = res.json()["id"]
        print(f"Attribute: {attr_id}")
        
        # 4. Create Relation
        res = requests.post(f"{BASE_URL}/relation-nodes", json={
            "name": "R1", "x": 100, "y": 0, "diagram_id": diagram_id
        })
        rel_id = res.json()["id"]
        print(f"Relation: {rel_id}")
        
        # 5. Create Link
        print("Linking...")
        res = requests.post(f"{BASE_URL}/relation-links", json={
            "relation_id": rel_id,
            "entity_id": ent_id,
            "link_type": "solid",
            "diagram_id": diagram_id
        })
        if res.status_code != 200:
            print(f"Failed to create link: {res.text}")
            return
        print("Link created.")
        
        # 6. Check Result
        # Wait a moment for async if any (though logic seems sync)
        time.sleep(1)
        
        res = requests.get(f"{BASE_URL}/relation-nodes?diagram_id={diagram_id}")
        rels = res.json()
        target_rel = next(r for r in rels if r["id"] == rel_id)
        
        migrated = target_rel.get("migrated_attributes")
        print(f"Migrated Attributes: {json.dumps(migrated, indent=2)}")
        
        # Assertion
        if migrated and len(migrated) > 0:
            # Check content
            # Expect List[List[Dict]] where Dict has "is_key": True
            config = migrated[0]
            has_k1 = any(item['attribute_name'] == "E1.K1" and item['is_key'] for item in config)
            if has_k1:
                print("SUCCESS: Key K1 found in migrated_attributes.")
            else:
                print("FAILURE: Key K1 NOT found in migrated_attributes.")
        else:
            print("FAILURE: migrated_attributes is empty.")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        # Cleanup
        requests.delete(f"{BASE_URL}/diagrams/{diagram_id}")
        print("Cleanup done.")

if __name__ == "__main__":
    verify_api()
