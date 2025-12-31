import requests
import time

BASE_URL = "http://localhost:8000"

def verify_dirty_flag():
    print("--- Verifying Dirty Flag Logic ---")

    # 1. Reset to clean state
    print("\n1. Resetting ERD (Cleaning state)...")
    # To clean state, we must convert once.
    requests.get(f"{BASE_URL}/convert/erd")
    
    # Check state
    meta = requests.get(f"{BASE_URL}/diagram-metadata").json()
    print(f"Initial State: is_dirty = {meta.get('is_dirty')}")
    
    if meta.get('is_dirty'):
        print("ERROR: Should be clean after conversion!")
        return

    # 2. Move Entity (Visual Change)
    print("\n2. Moving Entity (Visual Change)...")
    entities = requests.get(f"{BASE_URL}/entities").json()
    if entities:
        ent = entities[0]
        ent["x"] += 10
        requests.put(f"{BASE_URL}/entities/{ent['id']}", json=ent)
        print(f"Moved entity {ent['name']}.")
    else:
        print("No entities found.")
        return

    # 3. Check Dirty Flag
    meta = requests.get(f"{BASE_URL}/diagram-metadata").json()
    print(f"State after Move: is_dirty = {meta.get('is_dirty')}")
    
    if meta.get('is_dirty'):
        print("FAILURE: Diagram marked dirty after visual move!")
    else:
        print("SUCCESS: Diagram remains clean after visual move.")

if __name__ == "__main__":
    verify_dirty_flag()
