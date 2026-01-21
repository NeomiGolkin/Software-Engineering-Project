
import time
import os
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager # Ensure this package is available or use standard driver
from dotenv import load_dotenv, find_dotenv
from supabase import create_client, Client
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.color import Color

# --- Configuration ---
# Robust env loading matching user preference style
env_path = os.path.join(os.getcwd(), 'backend', '.env')
if not os.path.exists(env_path):
    # Try user provided style fallback
    env_path = find_dotenv("../backend/.env")

print(f"Loading env from: {env_path}")
load_dotenv(env_path)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL:
    # Try VITE prefix if standard failing
    SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
    SUPABASE_KEY = os.getenv("VITE_SUPABASE_KEY")

if not SUPABASE_URL:
    raise ValueError("SUPABASE_URL not found in environment variables")

BASE_URL = "http://localhost:5173"
EMAIL = "test@gmail.com"
PASSWORD = "Password123!"
PROJECT_NAME = "SQL Conversion Proj"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Expected Exact SQL Output (Updated to match Backend Naming & Composite PK)
EXPECTED_FULL_SQL = """-- SQL DDL (Generated from ERD) --
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE "USER" (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    u_id VARCHAR(255) UNIQUE NOT NULL
);

CREATE TABLE "ROLE" (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    r_id VARCHAR(255) UNIQUE NOT NULL
);

-- Relations (Junction Tables) --
CREATE TABLE "USER_ROLE" (
    user_u_id UUID REFERENCES "USER"(id) NOT NULL,
    role_r_id UUID REFERENCES "ROLE"(id) NOT NULL,
    PRIMARY KEY (user_u_id, role_r_id)
);"""

def normalize_sql(sql_str):
    """Normalize SQL string by stripping whitespace/newlines for robust comparison."""
    return "\n".join([line.strip() for line in sql_str.splitlines() if line.strip()])

def ensure_user_exists(driver, wait):
    """
    Ensures the user exists in Supabase. 
    If not, performs a quick registration flow via Selenium to satisfy precondition.
    """
    print("--- [SETUP] Checking if user exists... ---")
    res = supabase.table("users").select("id").eq("email", EMAIL).execute()
    if res.data:
        print("User exists. Precondition satisfied.")
        return

    print("User MUST exist (Precondition). Registering via Selenium...")
    driver.get(BASE_URL)
    
    # Click Sign Up
    try:
        sign_up_link = wait.until(EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Sign Up')]")))
        sign_up_link.click()
        
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Sign Up')]")))
        
        email_in = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input[type='email']")))
        email_in.clear()
        email_in.send_keys(EMAIL)
        
        pass_in = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
        pass_in.clear()
        pass_in.send_keys(PASSWORD)
        
        driver.find_element(By.XPATH, "//button[contains(text(), 'Sign Up')]").click()
        
        # Wait for redirection to Login
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))
        print("Registration complete. User created.")
    except Exception as e:
        print(f"Failed to ensure user exists: {e}")
        raise e

def test_sql_conversion():
    print("Setting up Chrome Driver...")
    options = webdriver.ChromeOptions()
    # options.add_argument("--headless")
    
    # Use ChromeDriverManager if available, or default
    try:
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    except:
        driver = webdriver.Chrome(options=options)
        
    driver.maximize_window()
    wait = WebDriverWait(driver, 15)
    actions = ActionChains(driver)

    try:
        # Precondition check
        ensure_user_exists(driver, wait)

        # Cleanup potential previous run
        try:
             print("Cleaning up previous project instances...")
             user_res = supabase.table("users").select("id").eq("email", EMAIL).execute()
             if user_res.data:
                 uid = user_res.data[0]['id']
                 # Delete strictly by name (test isolation)
                 supabase.table("diagram_metadata").delete().eq("user_id", uid).eq("name", PROJECT_NAME).execute()
        except Exception as e:
             print(f"Cleanup warning: {e}")

        # ----------------------------------------------------------------
        # Step 1: Login
        # ----------------------------------------------------------------
        print("\n--- Step 1: Login ---")
        driver.get(f"{BASE_URL}/login")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))
        
        driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(EMAIL)
        driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(PASSWORD)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]").click()
        
        # 2FA
        mock_code_el = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        code = mock_code_el.text.split(":")[1].strip()
        driver.find_element(By.CSS_SELECTOR, "input[placeholder='123456']").send_keys(code)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()
        
        # Verify Dashboard
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))

        # ----------------------------------------------------------------
        # Step 2: New Project
        # ----------------------------------------------------------------
        print("\n--- Step 2: Create Project ---")
        driver.find_element(By.XPATH, "//button[contains(text(), 'New Project')]").click()
        alert = wait.until(EC.alert_is_present())
        alert.send_keys(PROJECT_NAME)
        alert.accept()
        
        print("Waiting for Canvas...")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))

        # --- Fetch Diagram ID for Validation ---
        print("Fetching Diagram ID from DB...")
        time.sleep(1) # Let backend process creation
        user_res = supabase.table("users").select("id").eq("email", EMAIL).single().execute()
        user_id = user_res.data['id']
        diag_res = supabase.table("diagram_metadata").select("id").eq("user_id", user_id).eq("name", PROJECT_NAME).order("created_at", desc=True).limit(1).execute()
        if not diag_res.data:
            raise Exception("Project not found in DB!")
        diagram_id = diag_res.data[0]['id']
        print(f"Diagram ID: {diagram_id}")

        # --- Helpers for Canvas ---
        def drag_entity(x_off, y_off):
            source = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'Entity')]")))
            actions.drag_and_drop_by_offset(source, x_off, y_off).perform()
            time.sleep(2)

        def drag_relation(x_off, y_off):
             source = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'Relation')]")))
             actions.drag_and_drop_by_offset(source, x_off, y_off).perform()
             time.sleep(2)
        
        def safe_rename(element, new_name):
            actions.context_click(element).perform()
            time.sleep(1)
            wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'שנה שם')]"))).click()
            wait.until(EC.alert_is_present())
            driver.switch_to.alert.send_keys(new_name)
            driver.switch_to.alert.accept()
            time.sleep(1)

        def add_pk_attribute(entity_name, attribute_name):
            ent = driver.find_element(By.XPATH, f"//div[text()='{entity_name}']")
            actions.context_click(ent).perform()
            time.sleep(1)
            wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'הוסף תכונה')]"))).click()
            time.sleep(1)
            
            # Find closest attribute (heuristic: last one)
            attrs = driver.find_elements(By.XPATH, "//div[text()='Attribute']")
            target_attr = attrs[-1]
            
            # Rename
            actions.context_click(target_attr).perform()
            wait.until(EC.alert_is_present())
            driver.switch_to.alert.send_keys(attribute_name)
            driver.switch_to.alert.accept()
            time.sleep(1)
            
            # PK
            target_attr = driver.find_element(By.XPATH, f"//div[text()='{attribute_name}']")
            actions.double_click(target_attr).perform()
            time.sleep(1)

        # ----------------------------------------------------------------
        # Step 3, 4: Entity User (U_ID)
        # ----------------------------------------------------------------
        print("\n--- Step 3-5: User Entity ---")
        drag_entity(200, 150)
        # Assuming first entity on empty canvas
        ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        user_ent = ents[-1] # Newest
        safe_rename(user_ent, "User")
        safe_rename(user_ent, "User")
        add_pk_attribute("User", "U_ID")

        # Validation: Verify User
        print(">> Validating User & U_ID in Supabase...")
        ent_chk = supabase.table("entities").select("*").eq("diagram_id", diagram_id).eq("name", "User").execute()
        assert len(ent_chk.data) == 1, "User entity not found in DB"
        u_ent_id = ent_chk.data[0]['id']
        
        attr_chk = supabase.table("attributes").select("*").eq("entity_id", u_ent_id).eq("name", "U_ID").execute()
        assert len(attr_chk.data) == 1, "U_ID attribute not found in DB"
        assert attr_chk.data[0]['is_key'] == True, "U_ID is not marked as key in DB"

        # ----------------------------------------------------------------
        # Step 6, 7: Entity Role (R_ID)
        # ----------------------------------------------------------------
        print("\n--- Step 6-7: Role Entity ---")
        drag_entity(600, 150)
        ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        role_ent = ents[-1] # Newest
        # Might be named Entity2
        safe_rename(role_ent, "Role")
        safe_rename(role_ent, "Role")
        add_pk_attribute("Role", "R_ID")

        # Validation: Verify Role
        print(">> Validating Role & R_ID in Supabase...")
        ent_chk = supabase.table("entities").select("*").eq("diagram_id", diagram_id).eq("name", "Role").execute()
        assert len(ent_chk.data) == 1, "Role entity not found in DB"
        r_ent_id = ent_chk.data[0]['id']
        
        attr_chk = supabase.table("attributes").select("*").eq("entity_id", r_ent_id).eq("name", "R_ID").execute()
        assert len(attr_chk.data) == 1, "R_ID attribute not found in DB"
        assert attr_chk.data[0]['is_key'] == True, "R_ID is not marked as key in DB"

        # ----------------------------------------------------------------
        # Step 8, 9: Relation User_Role
        # ----------------------------------------------------------------
        print("\n--- Step 8-9: Relation User_Role ---")
        drag_relation(400, 250)
        rels = driver.find_elements(By.XPATH, "//div[contains(text(), 'Relation')]")
        rel_ent = rels[-1]
        safe_rename(rel_ent, "User_Role")

        # Connect
        print("Connecting...")
        
        # 1. Connect User <-> Relation (User_Role)
        # Use simple clicks for the first one, it usually works fine directly
        rel_node = driver.find_element(By.XPATH, "//div[text()='User_Role']")
        user_node = driver.find_element(By.XPATH, "//div[text()='User']")
        
        print(" Link 1: User_Role -> User")
        actions.click(rel_node).pause(0.5).click(user_node).perform()
        time.sleep(2)
        
        # 2. CRITICAL: Deselect everything by clicking safely on the body background
        # This fixes the issue where the Relation remains "selected" and blocks the next click
        print(" Resetting selection (Click Body)...")
        body = driver.find_element(By.TAG_NAME, 'body')
        actions.move_to_element_with_offset(body, 10, 10).click().perform()
        time.sleep(1)

        # 3. Connect Relation (User_Role) <-> Role
        # Re-find elements to ensure freshness
        rel_node = driver.find_element(By.XPATH, "//div[text()='User_Role']")
        role_node = driver.find_element(By.XPATH, "//div[text()='Role']")
        
        print(" Link 2: User_Role -> Role")
        # Use ActionChains with pauses to simulate deliberate human click
        # Move to Rel -> Wait -> Click -> Wait -> Move to Role -> Wait -> Click
        actions.move_to_element(rel_node).pause(0.5).click().pause(0.5).perform()
        time.sleep(0.5) # Wait for UI to enter "connect mode" (yellow/orange highlight)
        actions.move_to_element(role_node).pause(0.5).click().pause(0.5).perform()
        time.sleep(4) # Wait for link creation

        # Validation: Verify Relation
        print(">> Validating User_Role Relation & Keys in Supabase...")
        rel_chk = supabase.table("relations").select("*").eq("diagram_id", diagram_id).eq("name", "User_Role").execute()
        assert len(rel_chk.data) == 1, "User_Role relation not found in DB"
        
        migrated = rel_chk.data[0]['migrated_attributes']
        assert migrated and len(migrated) > 0, "No migrated attributes found"
        print(f"Migrated: {migrated}")
        
        # Check for U_ID and R_ID as keys
        # The structure is List[List[Dict]] (list of configurations)
        # We access the first configuration [0]
        active_config = migrated[0]
        keys = [m['attribute_name'] for m in active_config if m.get('is_key')]
        print(f"Keys in Relation: {keys}")
        
        has_uid = any("U_ID" in k for k in keys)
        has_rid = any("R_ID" in k for k in keys)
        assert has_uid and has_rid, f"Missing PKs in relation. Found: {keys}"


        # ----------------------------------------------------------------
        # Step 10: Convert SQL
        # ----------------------------------------------------------------
        print("\n--- Step 10: Split Screen & Convert ---")
        # Split Screen
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Conversions')]"))).click()
        time.sleep(1)
        
        # Convert Button (Sidebar)
        try:
            sql_btn = wait.until(EC.presence_of_element_located((By.XPATH, "//button[contains(text(), 'SQL')]")))
            # Scroll into view just in case it is hidden at the bottom of sidebar
            driver.execute_script("arguments[0].scrollIntoView(true);", sql_btn)
            time.sleep(0.5) # Allow scroll animation
            
            wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'SQL')]"))).click()
        except:
             # Retry once with explicit key press or JS click if standard failed
             print("Click failed, retrying with JS...")
             sql_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'SQL')]")
             driver.execute_script("arguments[0].click();", sql_btn)

        # Wait for generation (instead of fixed sleep)
        print("Waiting for SQL content...")
        def sql_ready(d):
            h = d.find_element(By.XPATH, "//h3[contains(text(), 'המרת SQL')]")
            s = h.find_element(By.XPATH, "./..")
            t = s.find_element(By.TAG_NAME, "textarea")
            val = t.get_attribute("value")
            return val and len(val.strip()) > 50 # Heuristic for success
        
        try:
             wait.until(sql_ready)
        except:
             print("Wait for SQL failed, continuing to verify current state...")

        # ----------------------------------------------------------------
        # Step 11: Verify Output
        # ----------------------------------------------------------------
        print("\n--- Step 11: Verify SQL ---")
        # Find 3rd textarea or by hierarchy
        # Sidebar section: Header 'המרת SQL' -> div -> textarea
        header = driver.find_element(By.XPATH, "//h3[contains(text(), 'המרת SQL')]")
        section = header.find_element(By.XPATH, "./..")
        textarea = section.find_element(By.TAG_NAME, "textarea")
        
        sql_content = textarea.get_attribute("value")
        print(f"Generated SQL:\n{sql_content}")
        
        # Exact match verification
        norm_gen = normalize_sql(sql_content)
        norm_exp = normalize_sql(EXPECTED_FULL_SQL)
        
        if norm_gen == norm_exp:
             print("  [V] SUCCESS: Generated SQL matches EXPECTED exactly (ignoring whitespace).")
        else:
             print("  [X] FAILURE: SQL Mismatch!")
             print("  --- Expected ---")
             print(norm_exp)
             print("  --- Actual ---")
             print(norm_gen)
             # Optional: Diff or Assert
             assert norm_gen == norm_exp, "SQL Output did not match expected strict format!"

        # ----------------------------------------------------------------
        # Step 12: Logout
        # ----------------------------------------------------------------
        print("\n--- Step 12: Logout ---")
        driver.back() # Navigate back to dashboard
        time.sleep(2)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Logout')]").click()
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))

        # ----------------------------------------------------------------
        # Step 13: Re-Login
        # ----------------------------------------------------------------
        print("\n--- Step 13: Re-Login ---")
        driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(EMAIL)
        driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(PASSWORD)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]").click()
        
        mock = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        code = mock.text.split(":")[1].strip()
        driver.find_element(By.CSS_SELECTOR, "input[placeholder='123456']").send_keys(code)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()
        
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))

        # ----------------------------------------------------------------
        # Step 14-16: Persistence Check
        # ----------------------------------------------------------------
        print("\n--- Step 14-16: Verify Persistence ---")
        driver.find_element(By.XPATH, f"//div[text()='{PROJECT_NAME}']").click()
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))
        time.sleep(2)
        
        # Open Split Screen if needed
        try:
             driver.find_element(By.XPATH, "//button[contains(text(), 'מסך מפוצל')]").click()
             time.sleep(1)
        except:
             pass 
             
        # Check Content
        header = driver.find_element(By.XPATH, "//h3[contains(text(), 'המרת SQL')]")
        section = header.find_element(By.XPATH, "./..")
        textarea = section.find_element(By.TAG_NAME, "textarea")
        new_sql = textarea.get_attribute("value")
        
        assert new_sql == sql_content, "SQL content did not persist!"
        print("Persistence Verified: Content matches.")
        
        # Check Button Color
        sql_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'SQL')]")
        bg = sql_btn.value_of_css_property("background-color")
        color = Color.from_string(bg)
        print(f"Button Color: {color.hex}")
        
        # Green check
        assert color.hex.lower() == "#28a745", f"Expected Green (#28a745), got {color.hex}"
        print("Persistence Verified: Button is Green.")

        print("\nTEST PASSED: SQL Scenario Completed.")

    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        driver.save_screenshot(f"fail_sql_{timestamp}.png")
        raise e
    finally:
        driver.quit()

if __name__ == "__main__":
    test_sql_conversion()
