import requests
import uuid

BASE_URL = "http://localhost:8000"

def register_user(email, password):
    # Register
    # Note: If user exists, we might need to login or use a random email
    # Let's use random emails to be safe
    try:
        res = requests.post(f"{BASE_URL}/auth/register", json={"email": email, "password": password})
        if res.status_code == 200:
            return True
        if "already registered" in res.text:
            return True # Assume exists
    except Exception as e:
        print(f"Failed to register {email}: {e}")
        return False
    return False

def login_and_get_cookie(email, password):
    s = requests.Session()
    # 1. Login
    res = s.post(f"{BASE_URL}/auth/login", json={"email": email, "password": password})
    if res.status_code != 200:
        print(f"Login failed for {email}: {res.text}")
        return None
    
    # 2. Get code (mocked response)
    data = res.json()
    temp_token = data["temp_token"]
    code = data.get("dev_code_hint")
    if not code:
        print("No dev code hint found")
        return None
        
    # 3. Verify 2FA
    res2 = s.post(f"{BASE_URL}/auth/verify-2fa", json={"temp_token": temp_token, "code": code})
    if res2.status_code != 200:
        print(f"2FA failed for {email}: {res2.text}")
        return None
        
    # Session now has cookie
    return s

def test_workspaces():
    print("=== Starting Workspace Verification ===")
    
    # Random suffix to avoid collisions
    suffix = str(uuid.uuid4())[:8]
    email_a = f"user_a_{suffix}@test.com"
    email_b = f"user_b_{suffix}@test.com"
    password = "password123"
    
    print(f"1. Registering {email_a} and {email_b}...")
    register_user(email_a, password)
    register_user(email_b, password)
    
    # Login User A
    print(f"2. Logging in User A...")
    session_a = login_and_get_cookie(email_a, password)
    if not session_a:
        print("[FAIL] Could not login User A")
        return

    # Create Diagram A
    print(f"3. User A creating 'Diagram A'...")
    res_a = session_a.post(f"{BASE_URL}/diagrams", json={"name": f"Diagram A {suffix}", "description": "Private A"})
    if res_a.status_code != 200:
        print(f"[FAIL] User A failed to create diagram: {res_a.text}")
        return
    diagram_a_id = res_a.json()["id"]
    print(f"   -> Created {diagram_a_id}")
    
    # Login User B
    print(f"4. Logging in User B...")
    session_b = login_and_get_cookie(email_b, password)
    if not session_b:
        print("[FAIL] Could not login User B")
        return
        
    # Check User B's diagrams
    print(f"5. User B resolving diagrams (Should be empty or own)...")
    res_list_b = session_b.get(f"{BASE_URL}/diagrams")
    diagrams_b = res_list_b.json()
    
    # Verify A is NOT in B
    found = any(d["id"] == diagram_a_id for d in diagrams_b)
    if found:
        print(f"[FAIL] SECURITY LEAK! User B can see User A's diagram {diagram_a_id}")
    else:
        print(f"[OK] User B cannot see User A's diagram.")
        
    # Create Diagram B
    print(f"6. User B creating 'Diagram B'...")
    res_b = session_b.post(f"{BASE_URL}/diagrams", json={"name": f"Diagram B {suffix}", "description": "Private B"})
    diagram_b_id = res_b.json()["id"]
    
    # Check User B sees B
    res_list_b_2 = session_b.get(f"{BASE_URL}/diagrams")
    diagrams_b_2 = res_list_b_2.json()
    if any(d["id"] == diagram_b_id for d in diagrams_b_2):
        print(f"[OK] User B sees their own diagram.")
    else:
        print(f"[FAIL] User B cannot see their own diagram!")

    print("=== Verification Complete ===")

if __name__ == "__main__":
    test_workspaces()
