import requests
import time

BASE_URL = "http://localhost:8000"

def test_persistence():
    print("--- Starting Persistence Test ---")

    # 1. Reset ERD (force dirty)
    print("\n1. Resetting ERD...")
    requests.post(f"{BASE_URL}/convert/reset-erd")
    
    # 2. First Conversion (Should calculate)
    print("\n2. First Conversion (Should calculate)...")
    start = time.time()
    res1 = requests.get(f"{BASE_URL}/convert/erd").json()
    print(f"Time: {time.time() - start:.4f}s")
    print(f"Result: {res1.get('text')[:50]}...")

    # 3. Second Conversion (Should be cached)
    print("\n3. Second Conversion (Should be cached)...")
    start = time.time()
    res2 = requests.get(f"{BASE_URL}/convert/erd").json()
    print(f"Time: {time.time() - start:.4f}s")
    print(f"Result: {res2.get('text')[:50]}...")
    
    # 4. Visual Change (Move Entity) - Should NOT mark dirty
    print("\n4. Making Visual Change (Moving Entity)...")
    # Get an entity first
    entities = requests.get(f"{BASE_URL}/entities").json()
    if entities:
        ent = entities[0]
        original_x = ent["x"]
        ent["x"] += 10
        requests.put(f"{BASE_URL}/entities/{ent['id']}", json=ent)
        print(f"Moved entity {ent['name']} from {original_x} to {ent['x']}")
    else:
        print("No entities found to move.")

    # 5. Third Conversion (Should STILL be cached)
    print("\n5. Third Conversion (Should STILL be cached)...")
    start = time.time()
    res3 = requests.get(f"{BASE_URL}/convert/erd").json()
    print(f"Time: {time.time() - start:.4f}s")
    # Ideally we'd check logs, but timing/response is a proxy.
    
    # 6. Logical Change (Rename Entity) - Should mark dirty
    print("\n6. Making Logical Change (Renaming Entity)...")
    if entities:
        ent = entities[0] # Refetch or reuse? Reuse is risky if ID changed? ID is static.
        ent["name"] = ent["name"] + "_TEST"
        requests.put(f"{BASE_URL}/entities/{ent['id']}", json=ent)
        print(f"Renamed entity to {ent['name']}")

    # 7. Fourth Conversion (Should calculate)
    print("\n7. Fourth Conversion (Should calculate)...")
    start = time.time()
    res4 = requests.get(f"{BASE_URL}/convert/erd").json()
    print(f"Time: {time.time() - start:.4f}s")
    print(f"Result: {res4.get('text')[:50]}...")

    # Cleanup (Rename back)
    if entities:
        ent["name"] = ent["name"].replace("_TEST", "")
        requests.put(f"{BASE_URL}/entities/{ent['id']}", json=ent)
        print("\nCleanup: Renamed entity back.")

if __name__ == "__main__":
    test_persistence()
