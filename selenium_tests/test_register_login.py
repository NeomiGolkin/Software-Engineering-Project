import time
import re
import os
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv

# Try importing supabase, handle missing dependency
try:
    from supabase import create_client, Client
except ImportError:
    print("Warning: 'supabase' package not found. Cleanup step might fail if running outside the backend environment.")
    sys.exit(1)

# --- Configuration ---
# Load env from backend/.env
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_ENV_PATH = os.path.join(BASE_DIR, "backend", ".env")
load_dotenv(BACKEND_ENV_PATH)

SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
SUPABASE_KEY = os.getenv("VITE_SUPABASE_KEY")

# Test Data
BASE_URL = "http://localhost:5173"
EMAIL = "test@gmail.com"
PASSWORD = "Password123!"


def cleanup_user():
    """
    Delete the test user from Supabase using robust cascade logic.
    Reflects backend logic (delete children first).
    """
    print("--- [CLEANUP] Checking for existing user... ---")
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("Error: Supabase credentials not found in backend/.env")
        return

    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        
        # 1. Get User ID
        res = supabase.table("users").select("id").eq("email", EMAIL).execute()
        if not res.data:
            print("User does not exist. Clean slate.")
            return

        user_id = res.data[0]["id"]
        print(f"Found existing user {EMAIL} (ID: {user_id}). Deleting data...")

        # 2. Get User's Diagrams
        d_res = supabase.table("diagram_metadata").select("id").eq("user_id", user_id).execute()
        diagram_ids = [d["id"] for d in d_res.data] if d_res.data else []
        
        if diagram_ids:
            print(f"Deleting {len(diagram_ids)} diagrams and their contents...")
            # 3. Delete Diagram Contents (Entities, Attributes, Relations, Links)
            # Note: Using a loop or bulk delete if supported
            for d_id in diagram_ids:
                # We simply ignore errors if tables are empty/constraints are fine
                try: 
                    supabase.table("relation_links").delete().eq("diagram_id", d_id).execute()
                    supabase.table("relations").delete().eq("diagram_id", d_id).execute()
                    supabase.table("attributes").delete().eq("diagram_id", d_id).execute()
                    supabase.table("entities").delete().eq("diagram_id", d_id).execute()
                except Exception as inner_e:
                    print(f"Warning deleting content for diagram {d_id}: {inner_e}")
            
            # 4. Delete Diagrams
            supabase.table("diagram_metadata").delete().in_("id", diagram_ids).execute()

        # 5. Delete User
        supabase.table("users").delete().eq("id", user_id).execute()
        print("User and all associated data deleted.")
            
    except Exception as e:
        print(f"Error during cleanup: {e}")
        print("WARNING: Cleanup failed. Registration might fail if user exists.")


def test_register_and_login():
    # Run Cleanup First
    # ==========================================
    # --- DELETE THIS SECTION TO REMOVE AUTO-CLEANUP ---
    cleanup_user()
    # ==========================================

    # Setup Chrome Driver
    print("Setting up Chrome Driver...")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    driver.set_window_size(1200, 800)
    wait = WebDriverWait(driver, 10)

    try:
        print(f"Navigating to {BASE_URL}...")
        driver.get(BASE_URL)

        # --- Step 1: Click Sign Up on Log In page ---
        print("Step 1: Clicking 'Sign Up' link...")
        sign_up_link = wait.until(EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Sign Up')] | //button[contains(text(), 'Sign Up')]")))
        sign_up_link.click()
        
        # Verify we are on Sign Up page
        try:
             wait.until(EC.url_contains("signup"))
        except:
             pass 
        
        # --- Step 2: Enter email and password ---
        print("Step 2: Entering registration details...")
        email_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input[type='email']")))
        password_input = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
        
        email_input.clear()
        email_input.send_keys(EMAIL)
        password_input.clear()
        password_input.send_keys(PASSWORD)

        assert email_input.get_attribute('value') == EMAIL, "Email input value mismatch"

        # --- Step 3: Click Sign Up button ---
        print("Step 3: Clicking 'Sign Up' button...")
        submit_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'Sign Up')]")
        submit_btn.click()

        # Expected: Redirect back to Log In
        print("Waiting for redirection to Log In...")
        wait.until(EC.text_to_be_present_in_element((By.TAG_NAME, "h2"), "Log In"))

        # --- Step 4: Login with created user ---
        print("Step 4: Entering login details...")
        login_email = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input[type='email']")))
        login_password = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
        
        login_email.clear()
        login_email.send_keys(EMAIL)
        login_password.clear()
        login_password.send_keys(PASSWORD)

        # --- Step 5: Click Next ---
        print("Step 5: Clicking 'Next' button...")
        next_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]")
        next_btn.click()

        # --- Step 6: Get Mock Code and Enter it ---
        print("Step 6: Retrieving and entering mock code...")
        
        try:
            # First, check if there's an error message (fast check)
            error_msg = driver.find_elements(By.XPATH, "//div[contains(@style, 'color: red')]")
            if error_msg and error_msg[0].is_displayed():
                 raise Exception(f"Login failed with message: {error_msg[0].text}")

            mock_code_element = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        except Exception as e:
            # Double check for error message if wait failed
            error_msg = driver.find_elements(By.XPATH, "//div[contains(@style, 'color: red')]")
            if error_msg and error_msg[0].is_displayed():
                 raise Exception(f"Login failed with message: {error_msg[0].text}")
            raise e
        
        hint_text = mock_code_element.text
        print(f"Captured Hint Text: {hint_text}")
        
        match = re.search(r'Mock Code:\s*(\d{4,6})', hint_text)
        assert match, f"Could not find 6-digit mock code in text: '{hint_text}'"
        
        code = match.group(1)
        print(f"Extracted Code: {code}")

        code_input = driver.find_element(By.CSS_SELECTOR, "input[type='text']")
        code_input.clear()
        code_input.send_keys(code)
        
        assert code_input.get_attribute('value') == code, "Code input value mismatch"

        # --- Step 7: Click Verify ---
        print("Step 7: Clicking 'Verify'...")
        verify_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]")
        verify_btn.click()

        # --- Step 8: Visual check of Main Page ---
        print("Step 8: Verifying 'ERD Projects' page...")
        wait.until(EC.url_contains("/")) 
        # Wait specifically for the H1 title
        dashboard_title = wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))
        assert dashboard_title.is_displayed(), "Dashboard title 'ERD Projects' not visible"
        
        print("SUCCESS: Registered and Logged in.")

        # --- Step 9: Checkout / Logout ---
        print("Step 9: Clicking Logout...")
        try:
             logout_btn = driver.find_element(By.XPATH, "//button[contains(@class, 'bg-red') or contains(text(), 'Logout')]")
        except:
             logout_btn = driver.find_element(By.XPATH, "//button[text()='Logout']")
        
        logout_btn.click()
        
        # Verify returned to Login
        wait.until(EC.text_to_be_present_in_element((By.TAG_NAME, "h2"), "Log In"))
        assert "Log In" in driver.find_element(By.TAG_NAME, "h2").text, "Did not return to Log In page"

        # --- Step 10: Re-login ---
        print("Step 10: Re-logging in...")
        login_email = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input[type='email']")))
        login_password = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
        
        login_email.clear()
        login_email.send_keys(EMAIL)
        login_password.clear()
        login_password.send_keys(PASSWORD)
        
        driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]").click()

        # --- Step 11: New Code and Verify ---
        print("Step 11: Entering new mock code...")
        
        mock_code_element = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        
        hint_text = mock_code_element.text
        match = re.search(r'Mock Code:\s*(\d{4,6})', hint_text)
        assert match, "Could not find new verification code"
        
        new_code = match.group(1)
        print(f"Found new code: {new_code}")

        code_input = driver.find_element(By.CSS_SELECTOR, "input[type='text']")
        code_input.clear()
        code_input.send_keys(new_code)
        
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()

        # --- Step 12: Visual check for email ---
        print("Step 12: Checking for user email in header...")
        
        wait.until(EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "ERD Projects"))
        
        assert EMAIL in driver.page_source, f"Email {EMAIL} not found on dashboard header"
        
        print("TEST PASSED: Full flow completed successfully.")

    except AssertionError as e:
        print(f"TEST FAILED (Assertion): {e}")
        driver.save_screenshot("test_failed_assertion.png")
        raise e
    except Exception as e:
        print(f"TEST FAILED (Error): {e}")
        driver.save_screenshot("test_failed_error.png")
        raise e
    finally:
        print("Closing browser...")
        driver.quit()

if __name__ == "__main__":
    test_register_and_login()
