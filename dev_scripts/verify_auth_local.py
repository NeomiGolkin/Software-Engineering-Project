import requests
import time
import sys

BASE_URL = "http://localhost:8000"
EMAIL = f"test_user_{int(time.time())}@example.com"
PASSWORD = "testpassword123"

def print_step(step):
    print(f"\n=== {step} ===")

def test_auth_flow():
    # 1. Register
    print_step("1. Testing Registration")
    try:
        res = requests.post(f"{BASE_URL}/auth/register", json={"email": EMAIL, "password": PASSWORD})
        if res.status_code == 200:
            print(f"[OK] Registered: {res.json()}")
        else:
            print(f"[FAIL] Registration Failed: {res.text}")
            return
    except requests.exceptions.ConnectionError:
        print("[FAIL] Could not connect to backend. Is it running on port 8000?")
        return

    # 2. Login (Get Temp Token + Code)
    print_step("2. Testing Login")
    res = requests.post(f"{BASE_URL}/auth/login", json={"email": EMAIL, "password": PASSWORD})
    if res.status_code != 200:
        print(f"[FAIL] Login Failed: {res.text}")
        return
    
    data = res.json()
    temp_token = data.get("temp_token")
    mock_code = data.get("dev_code_hint")
    print(f"[OK] Login Initialized. Code: {mock_code}")

    if not mock_code:
        print("[FAIL] No mock code returned (check backend logs if in prod mode)")
        return

    # 3. Verify 2FA
    print_step("3. Testing 2FA Verification")
    res = requests.post(f"{BASE_URL}/auth/verify-2fa", json={"temp_token": temp_token, "code": mock_code})
    if res.status_code != 200:
        print(f"[FAIL] Verification Failed: {res.text}")
        return
    
    print(f"[OK] 2FA Verified. Cookies received: {res.cookies.get_dict()}")
    session_cookie = res.cookies.get("session_token")

    # 4. Check /me
    print_step("4. Testing /me (Session)")
    res = requests.get(f"{BASE_URL}/auth/me", cookies={"session_token": session_cookie})
    if res.status_code == 200:
        print(f"[OK] Authenticated as: {res.json()}")
    else:
        print(f"[FAIL] /me Failed: {res.text}")

if __name__ == "__main__":
    test_auth_flow()
