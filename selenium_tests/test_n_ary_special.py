
import time
import os
import sys
import math
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv, find_dotenv
from supabase import create_client, Client
from selenium.webdriver.common.action_chains import ActionChains

# --- Configuration ---
# Match the user's robust environment loading pattern or fallbacks
env_path = os.path.join(os.getcwd(), 'backend', '.env')
if not os.path.exists(env_path):
    env_path = find_dotenv("../backend/.env")

load_dotenv(env_path)

SUPABASE_URL = os.getenv("SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY") or os.getenv("VITE_SUPABASE_KEY")

if not SUPABASE_URL:
    raise ValueError("Missing SUPABASE_URL")

BASE_URL = "http://localhost:5173"
EMAIL = "test@gmail.com"
PASSWORD = "Password123!"
PROJECT_NAME = "Test_Special_N-ary"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def ensure_user_exists(driver, wait):
    """
    Ensures the user exists in Supabase. 
    If not, performs a quick registration flow.
    """
    print("--- [SETUP] Checking if user exists... ---")
    res = supabase.table("users").select("id").eq("email", EMAIL).execute()
    if res.data:
        print("User exists. Precondition satisfied.")
        return

    print("User MUST exist (Precondition). Registering via Selenium...")
    driver.get(BASE_URL)
    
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
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))
        print("Registration complete.")
    except Exception as e:
        print(f"Failed to ensure user exists: {e}")
        raise e

def test_n_ary_special():
    print("Setting up Chrome Driver...")
    options = webdriver.ChromeOptions()
    try:
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    except:
        driver = webdriver.Chrome(options=options)
        
    driver.maximize_window()
    wait = WebDriverWait(driver, 15)
    actions = ActionChains(driver)

    try:
        ensure_user_exists(driver, wait)

        # Cleanup existing project
        print("Cleaning up previous project instances...")
        user_res = supabase.table("users").select("id").eq("email", EMAIL).execute()
        if user_res.data:
            uid = user_res.data[0]['id']
            supabase.table("diagram_metadata").delete().eq("user_id", uid).eq("name", PROJECT_NAME).execute()

        # Step 1: Login
        print("\n--- Step 1: Login ---")
        driver.get(f"{BASE_URL}/login")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))
        
        driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(EMAIL)
        driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(PASSWORD)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]").click()
        
        mock = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        code = mock.text.split(":")[1].strip()
        driver.find_element(By.CSS_SELECTOR, "input[placeholder='123456']").send_keys(code)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()
        
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))

        # Step 2: New Project
        print("\n--- Step 2: Create Project ---")
        driver.find_element(By.XPATH, "//button[contains(text(), 'New Project')]").click()
        alert = wait.until(EC.alert_is_present())
        alert.send_keys(PROJECT_NAME)
        alert.accept()
        
        print("Waiting for Canvas...")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))

        # Helper: Drag
        def drag_entity(x_dest, y_dest):
            # Count current entities
            current_ents = len(driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]"))
            
            source = wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'Entity')]")))
            actions.drag_and_drop_by_offset(source, x_dest, y_dest).perform()
            
            # Wait for new entity to appear
            def entity_count_increases(d):
                new_ents = d.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
                return len(new_ents) > current_ents
            
            wait.until(entity_count_increases)
            time.sleep(2) # Extra stability for rendering (User requested delays)

        def safe_rename(element, new_name):
            # Try loop for context menu
            time.sleep(0.5)
            for i in range(3):
                try:
                    actions.context_click(element).perform()
                    time.sleep(1.5) # Wait for menu animation
                    btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'שנה שם')]")))
                    btn.click()
                    break
                except:
                    print(f"Retry rename context click {i+1}...")
                    # Click body and retry
                    driver.find_element(By.TAG_NAME, 'body').click()
                    time.sleep(1) 
            
            wait.until(EC.alert_is_present())
            time.sleep(0.5)
            driver.switch_to.alert.send_keys(new_name)
            time.sleep(0.5)
            driver.switch_to.alert.accept()
            time.sleep(1.5)

        # Step 3: Create Entities A, B, C
        # Layout: A(200,150), B(600,150), C(400,450)
        # Relation(400,250)
        print("\n--- Step 3: Entities A, B, C ---")
        
        # A
        drag_entity(200, 150)
        ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        safe_rename(ents[-1], "A")
        
        # B
        drag_entity(600, 150)
        ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        safe_rename(ents[-1], "B")
        
        # C
        drag_entity(400, 450)
        ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        safe_rename(ents[-1], "C")
        
        # Step 4: Attribute C_PK
        print("\n--- Step 4: Attribute C_PK ---")
        c_ent = driver.find_element(By.XPATH, "//div[text()='C']")
        
        # Count current attributes
        initial_attr_count = len(driver.find_elements(By.XPATH, "//div[text()='Attribute']"))
        
        # Open Menu and Click Add Attribute
        actions.context_click(c_ent).perform()
        time.sleep(1.0) # Wait for menu
        # Verify menu opened
        add_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'הוסף תכונה')]")))
        add_btn.click()
        
        # Wait for attribute count to increase
        wait.until(lambda d: len(d.find_elements(By.XPATH, "//div[text()='Attribute']")) > initial_attr_count)
        time.sleep(1.0)
        
        attrs = driver.find_elements(By.XPATH, "//div[text()='Attribute']")
        attr = attrs[-1]
        
        actions.context_click(attr).perform()
        time.sleep(0.5)
        wait.until(EC.alert_is_present())
        time.sleep(0.5)
        driver.switch_to.alert.send_keys("C_PK")
        time.sleep(0.5)
        driver.switch_to.alert.accept()
        time.sleep(1.5)
        
        # Make Key
        attr = driver.find_element(By.XPATH, "//div[text()='C_PK']")
        actions.double_click(attr).perform()
        time.sleep(1.0)

        # Step 5: Relation
        print("\n--- Step 5: Relation & Connections ---")
        source = driver.find_element(By.XPATH, "//div[contains(text(), 'Relation')]")
        actions.drag_and_drop_by_offset(source, 400, 250).perform()
        time.sleep(2)
        
        # Connect to A
        print("Connecting Relation -> A")
        rel_node = driver.find_element(By.XPATH, "//div[text()='Relation']")
        a_node = driver.find_element(By.XPATH, "//div[text()='A']")
        actions.click(rel_node).pause(0.5).click(a_node).perform()
        time.sleep(2)
        
        # Deselect
        body = driver.find_element(By.TAG_NAME, 'body')
        actions.move_to_element_with_offset(body, 10, 10).click().perform()
        time.sleep(1)
        
        # Connect to B
        print("Connecting Relation -> B")
        # Refetch to avoid stale elements or UI updates shifting things
        rel_node = driver.find_element(By.XPATH, "//div[text()='Relation']")
        b_node = driver.find_element(By.XPATH, "//div[text()='B']")
        
        actions.move_to_element(rel_node).pause(0.5).click().pause(0.5).perform()
        time.sleep(0.5)
        # Verify mode? (hard to do visually via selenium without screenshot analysis)
        actions.move_to_element(b_node).pause(0.5).click().pause(0.5).perform()
        time.sleep(2.5)
        
        actions.move_to_element_with_offset(body, 10, 10).click().perform() # Deselect
        time.sleep(1)
        
        # Connect to C
        print("Connecting Relation -> C")
        rel_node = driver.find_element(By.XPATH, "//div[text()='Relation']")
        c_node = driver.find_element(By.XPATH, "//div[text()='C']")
        
        actions.move_to_element(rel_node).pause(0.5).click().pause(0.5).perform()
        time.sleep(0.5)
        actions.move_to_element(c_node).pause(0.5).click().pause(0.5).perform()
        time.sleep(2.5)
        
        actions.move_to_element_with_offset(body, 10, 10).click().perform() # Deselect
        time.sleep(1)

        # Helper: Get Edge Type
        def get_edge_type(line):
            marker = line.get_attribute("marker-end")
            # print(f"DEBUG: Marker state: {marker}")
            if not marker or marker == "none": return "line"
            if "triangle" in marker: return "triangle"
            if "circle" in marker: return "circle"
            return "line"

        # Helper: Ensure Line Type (Click Loop)
        def ensure_line_type(line, target_type, retries=10):
            print(f"Ensuring line is '{target_type}'...")
            
            # Debug: Print line coords
            try:
                x1, y1 = line.get_attribute("x1"), line.get_attribute("y1")
                x2, y2 = line.get_attribute("x2"), line.get_attribute("y2")
                print(f"DEBUG: Line Coords: ({x1},{y1}) -> ({x2},{y2})")
            except: pass

            for i in range(retries):
                current = get_edge_type(line)
                if current == target_type:
                    print(f"Verified: Line is now '{current}'.")
                    return
                
                print(f"Current type: {current}. Double-clicking (Attempt {i+1})...")
                
                # Method 1: Action Chains (Try once)
                if i % 2 == 0:
                    try:
                        actions.move_to_element(line).double_click().perform()
                    except: pass
                else:
                    # Method 2: Aggressive JS Event Sequence
                    # React needs a clean event sequence sometimes
                    print("Trying Aggressive JS Click...")
                    driver.execute_script("""
                        var element = arguments[0];
                        var opts = { bubbles: true, cancelable: true, view: window };
                        element.dispatchEvent(new MouseEvent('mousedown', opts));
                        element.dispatchEvent(new MouseEvent('mouseup', opts));
                        element.dispatchEvent(new MouseEvent('click', opts));
                        element.dispatchEvent(new MouseEvent('mousedown', opts));
                        element.dispatchEvent(new MouseEvent('mouseup', opts));
                        element.dispatchEvent(new MouseEvent('click', opts));
                        element.dispatchEvent(new MouseEvent('dblclick', opts));
                    """, line)
                
                time.sleep(1)
            
            raise Exception(f"Failed to set line type to {target_type} after {retries} attempts.")


        # Step 6: Change Line to B (Triangle)
        print("\n--- Step 6: Change Line to B (Triangle) ---")
        lines = driver.find_elements(By.TAG_NAME, "line")
        line_b = None
        for line in lines:
            try:
                # Filter: Only relation lines (stroke-width="2") are interactive
                if line.get_attribute("stroke-width") != "2":
                    continue
                    
                x1, x2 = float(line.get_attribute("x1")), float(line.get_attribute("x2"))
                # B is at X=600. Relation at X~500.
                # Line B is ENTIRELY to the right of X=400.
                # Ensure we don't pick Line A which has one end < 300.
                if min(x1, x2) > 400:
                    line_b = line
                    break
            except: continue
        
        if not line_b: raise Exception("Could not find line to Entity B")
        
        # Ensure B is Triangle
        ensure_line_type(line_b, "triangle")
        print("Waiting for backend processing (Triangle)...")
        time.sleep(2)

        # Step 7, 8: Change Line to C (Circle)
        print("\n--- Step 7-8: Change Line to C (Circle) ---")
        lines = driver.find_elements(By.TAG_NAME, "line")
        line_c = None
        for line in lines:
            try:
                # Filter: Only relation lines (stroke-width="2") are interactive
                if line.get_attribute("stroke-width") != "2":
                    continue

                y1, y2 = float(line.get_attribute("y1")), float(line.get_attribute("y2"))
                # C is at Y=450.
                # Line C goes DOWN. Max Y > 400.
                if max(y1, y2) > 400:
                    line_c = line
                    break
            except: continue
        
        if not line_c: raise Exception("Could not find line to Entity C")

        # Ensure C is Circle
        ensure_line_type(line_c, "circle")
        print("Waiting for backend processing (Circle)...")
        time.sleep(2)

        # Step 9: Verify Relations table (migrated attributes empty)
        print("\n--- Step 9: Verify Relations (migrated empty) ---")
        # Fetch ID
        user_res = supabase.table("users").select("id").eq("email", EMAIL).single().execute()
        user_id = user_res.data['id']
        diag_res = supabase.table("diagram_metadata").select("id").eq("user_id", user_id).eq("name", PROJECT_NAME).order("created_at", desc=True).limit(1).execute()
        diagram_id = diag_res.data[0]['id']

        rel_chk = supabase.table("relations").select("*").eq("diagram_id", diagram_id).execute()
        relation = rel_chk.data[0] # Should be only one
        migrated = relation.get("migrated_attributes")
        
        # Expect empty list or None? User says "empty list []"
        # Supabase might return None or [] depending on DB defaults.
        print(f"Migrated Attrs: {migrated}")
        assert migrated is None or len(migrated) == 0 or (len(migrated) > 0 and len(migrated[0]) == 0), f"Expected empty migrated attributes, got {migrated}"

        # Step 10: Verify attributes_special (C_PK twice)
        print("\n--- Step 10: Verify attributes_special ---")
        # C is the one with Circle?
        # Step text: "Verify attributes_special... Entity Marked with Circle (C) appears twice"
        # C has 'C_PK'.
        # We need C's ID.
        ent_c = supabase.table("entities").select("id").eq("diagram_id", diagram_id).eq("name", "C").single().execute()
        c_id = ent_c.data['id']
        
        # Get C_PK attribute ID
        attr_c = supabase.table("attributes").select("id").eq("entity_id", c_id).eq("name", "C_PK").single().execute()
        c_pk_id = attr_c.data['id']
        
        # Check special attributes table
        special_res = supabase.table("special_attributes").select("*").eq("diagram_id", diagram_id).eq("original_attribute_id", c_pk_id).execute()
        specials = special_res.data
        print(f"Special Entries for C_PK: {len(specials)}")
        
        # "once linked to A and once linked to B"
        # This implies 2 entries.
        assert len(specials) == 2, f"Expected 2 special attributes for C_PK, found {len(specials)}"
        
        # Optional: Verify targets are A and B?
        # We can fetch A and B ids and check 'current_entity_id'.
        
        # Step 11: Logout
        print("\n--- Step 11: Logout ---")
        driver.back() 
        print("Navigated back. Waiting for Dashboard...")
        time.sleep(2)
        
        # Click Logout
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Logout')]"))).click()
             
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))

        # Step 12: Re-login
        print("\n--- Step 12: Re-Login ---")
        driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(EMAIL)
        driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(PASSWORD)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]").click()
        
        mock = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        code = mock.text.split(":")[1].strip()
        driver.find_element(By.CSS_SELECTOR, "input[placeholder='123456']").send_keys(code)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()

        wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))

        # Step 13: Open Project
        print("\n--- Step 13: Open Project ---")
        driver.find_element(By.XPATH, f"//div[text()='{PROJECT_NAME}']").click()
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))
        time.sleep(2)

        # Step 14: Visual Check
        print("\n--- Step 14: Visual Check ---")
        # Check markers on SVG lines
        lines = driver.find_elements(By.TAG_NAME, "line")
        found_triangle = False
        found_circle = False
        
        for line in lines:
            marker = line.get_attribute("marker-end") # or markerEnd
            print(f"Line marker found: {marker}")
            if "triangle" in str(marker):
                found_triangle = True
            if "circle" in str(marker):
                found_circle = True
        
        assert found_triangle, "Triangle marker not found on reload!"
        assert found_circle, "Circle marker not found on reload!"
        print("Visual Check Passed: Markers persisted.")

        print("\nTEST PASSED: N-ary Special Relation Verified.")

    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        driver.save_screenshot(f"fail_nary_{timestamp}.png")
        raise e
    finally:
        driver.quit()

if __name__ == "__main__":
    test_n_ary_special()
