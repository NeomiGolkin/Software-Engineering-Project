
import time
import os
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
PROJECT_NAME = "Inheritance_Test"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def ensure_user_exists(driver, wait):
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
        
        driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(EMAIL)
        driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(PASSWORD)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Sign Up')]").click()
        
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))
        print("Registration complete.")
    except Exception as e:
        print(f"Failed to ensure user exists: {e}")
        raise e

def test_inheritance_diagram():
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
        print("\n--- Step 2: New Project ---")
        driver.find_element(By.XPATH, "//button[contains(text(), 'New Project')]").click()
        alert = wait.until(EC.alert_is_present())
        alert.send_keys(PROJECT_NAME)
        alert.accept()
        
        print("Waiting for Canvas...")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))

        # Helper: Drag
        def drag_entity(x_dest, y_dest):
            source = wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'Entity')]")))
            actions.drag_and_drop_by_offset(source, x_dest, y_dest).perform()
            time.sleep(1)

        def safe_rename(element, new_name):
            actions.context_click(element).perform()
            time.sleep(1)
            wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'שנה שם')]"))).click()
            wait.until(EC.alert_is_present())
            driver.switch_to.alert.send_keys(new_name)
            driver.switch_to.alert.accept()
            time.sleep(1)

        # Step 3: Drag two Entities
        print("\n--- Step 3: Drag Two Entities ---")
        # Layout: Person Left (300, 200), Student Right (700, 200)
        drag_entity(300, 200) 
        drag_entity(700, 200)
        time.sleep(2)
        
        ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        canvas_ents = []
        for e in ents:
            if "absolute" in e.get_attribute("style"):
                canvas_ents.append(e)
        
        if len(canvas_ents) < 2:
             canvas_ents = ents[-2:] 
             
        # Sort by X coordinate
        canvas_ents.sort(key=lambda x: x.location['x'])
        person_ent = canvas_ents[0]
        student_ent = canvas_ents[1]

        # Step 4: Rename First to Person, Add ID, Make Key
        print("\n--- Step 4: Setup Person ---")
        safe_rename(person_ent, "Person")
        
        person_ent = driver.find_element(By.XPATH, "//div[text()='Person']")
        actions.context_click(person_ent).perform()
        time.sleep(1)
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'הוסף תכונה')]"))).click()
        time.sleep(1)
        
        attrs = driver.find_elements(By.XPATH, "//div[contains(text(), 'Attribute')]")
        attr = attrs[-1]
        
        actions.context_click(attr).perform()
        wait.until(EC.alert_is_present())
        driver.switch_to.alert.send_keys("ID")
        driver.switch_to.alert.accept()
        time.sleep(1)
        
        attr = driver.find_element(By.XPATH, "//div[text()='ID']")
        actions.double_click(attr).perform()
        time.sleep(1)

        # Step 5: Rename Second to Student
        print("\n--- Step 5: Setup Student ---")
        safe_rename(student_ent, "Student")

        # Step 6: Drag Inheritance
        print("\n--- Step 6: Drag Inheritance ---")
        inh_sidebar = driver.find_element(By.XPATH, "//div[contains(text(), 'Inheritance') or contains(text(), 'ISA')]")
        actions.drag_and_drop_by_offset(inh_sidebar, 500, 350).perform()
        time.sleep(2)
        
        inh_nodes = driver.find_elements(By.XPATH, "//div[contains(text(), 'Inheritance') or contains(text(), 'ISA')]")
        inh_node = None
        for node in inh_nodes:
             if "absolute" in node.get_attribute("style"):
                 inh_node = node
                 break
        if not inh_node: inh_node = inh_nodes[-1] 

        # Step 7: Connect Inheritance -> Person
        print("\n--- Step 7: Connect Inheritance -> Person ---")
        person_node = driver.find_element(By.XPATH, "//div[text()='Person']")
        
        actions.click(inh_node).pause(0.5).click(person_node).perform()
        print("Waiting 4 seconds for line to render...")
        time.sleep(4)
        
        body = driver.find_element(By.TAG_NAME, 'body')
        actions.move_to_element_with_offset(body, 10, 10).click().perform()
        time.sleep(1)

        # Step 8: Double Click Line (Make Parent)
        print("\n--- Step 8: Double Click Line (Make Parent) ---")
        # Strategy: At this point, only 1 relation line should exist (from Step 7).
        lines = driver.find_elements(By.TAG_NAME, "line")
        target_line = None
        
        # Filter for "thick" lines typically used for relations (stroke-width=2)
        # Attribute lines are stroke-width=1
        candidate_lines = []
        for line in lines:
            if line.get_attribute("stroke-width") == "2":
                candidate_lines.append(line)
        
        print(f"Found {len(candidate_lines)} candidate relation lines.")
        
        if len(candidate_lines) == 1:
            target_line = candidate_lines[0]
            print("Found exactly one relation line. Selecting it.")
        elif len(candidate_lines) > 1:
            print(f"Found multiple lines: {len(candidate_lines)}. Finding closest to Person.")
            # Use distance logic as backup
            p_rect = person_node.rect
            p_center_x = p_rect['x'] + p_rect['width']/2
            
            # Person is at left (~300). Line should have an endpoint near it.
            # Pick the line with the smallest Minimum X coordinate (closest to left side)
            best_line = None
            min_x_val = 99999
            
            for line in candidate_lines:
                try:
                    x1 = float(line.get_attribute("x1"))
                    x2 = float(line.get_attribute("x2"))
                    min_x = min(x1, x2)
                    if min_x < min_x_val:
                        min_x_val = min_x
                        best_line = line
                except: pass
            
            target_line = best_line

        if not target_line:
             print("No specific line found, trying ANY line...")
             lines = driver.find_elements(By.TAG_NAME, "line")
             if lines: target_line = lines[-1]
             else: raise Exception("No lines found on canvas!")

        print("Double-clicking line...")
        actions.double_click(target_line).perform()
        time.sleep(3)

        dash = target_line.get_attribute("stroke-dasharray")
        print(f"Line Dash: {dash}")
        if not dash or dash == "none":
             # Try JS
             driver.execute_script("var evt = new MouseEvent('dblclick', {bubbles: true}); arguments[0].dispatchEvent(evt);", target_line)
             time.sleep(2)
             dash = target_line.get_attribute("stroke-dasharray")

        if not dash or dash == "none":
            raise Exception("Line failed to become dashed.")

        # Step 9: Connect Inheritance -> Student
        print("\n--- Step 9: Connect Inheritance -> Student ---")
        student_node = driver.find_element(By.XPATH, "//div[text()='Student']")
        actions.click(inh_node).pause(0.5).click(student_node).perform()
        print("Waiting 6 seconds after connection...")
        time.sleep(6)
        actions.move_to_element_with_offset(body, 10, 10).click().perform()

        # Step 10
        print("\n--- Step 10: DB Check Entities ---")
        user_res = supabase.table("users").select("id").eq("email", EMAIL).single().execute()
        user_id = user_res.data['id']
        diag_res = supabase.table("diagram_metadata").select("id").eq("user_id", user_id).eq("name", PROJECT_NAME).order("created_at", desc=True).limit(1).execute()
        diagram_id = diag_res.data[0]['id']
        
        ent_res = supabase.table("entities").select("*").eq("diagram_id", diagram_id).in_("name", ["Person", "Student"]).execute()
        p_data = next(e for e in ent_res.data if e['name'] == 'Person')
        s_data = next(e for e in ent_res.data if e['name'] == 'Student')
        assert p_data and s_data

        # Step 11
        print("\n--- Step 11: DB Check Attributes ---")
        attr_res = supabase.table("attributes").select("*").eq("entity_id", s_data['id']).eq("name", "ID").execute()
        assert attr_res.data

        # Step 12
        print("\n--- Step 12: DB Verify Attribute Data ---")
        migrated = attr_res.data[0]
        assert migrated['is_key'] == True
        assert migrated['x'] == 0
        assert migrated['y'] == 0
        assert migrated['origin_entity_id'] == p_data['id']

        # Helper for Visual Check
        def verify_lines(step_name):
            print(f"\n--- Visual Check: {step_name} ---")
            # Find Entities to get exact locations
            p_node = driver.find_element(By.XPATH, "//div[text()='Person']")
            s_node = driver.find_element(By.XPATH, "//div[text()='Student']")
            
            p_rect = p_node.rect
            s_rect = s_node.rect
            
            p_center = (p_rect['x'] + p_rect['width']/2, p_rect['y'] + p_rect['height']/2)
            s_center = (s_rect['x'] + s_rect['width']/2, s_rect['y'] + p_rect['height']/2)
            
            print(f"DEBUG: Person Center: {p_center}")
            print(f"DEBUG: Student Center: {s_center}")
            
            lines = driver.find_elements(By.TAG_NAME, "line")
            print(f"DEBUG: Found {len(lines)} lines.")
            
            p_dashed = False
            s_solid = False
            
            for i, line in enumerate(lines):
                try:
                    # Check styles
                    d = line.get_attribute("stroke-dasharray")
                    if not d: d = line.get_dom_attribute("stroke-dasharray")
                    if not d: d = line.value_of_css_property("stroke-dasharray")
                    
                    x1 = float(line.get_attribute("x1"))
                    y1 = float(line.get_attribute("y1"))
                    x2 = float(line.get_attribute("x2"))
                    y2 = float(line.get_attribute("y2"))
                    
                    # Distances to Person
                    d_p = min(
                        math.hypot(x1-p_center[0], y1-p_center[1]), 
                        math.hypot(x2-p_center[0], y2-p_center[1])
                    )
                    
                    # Distances to Student
                    d_s = min(
                        math.hypot(x1-s_center[0], y1-s_center[1]), 
                        math.hypot(x2-s_center[0], y2-s_center[1])
                    )
                    
                    print(f"Line {i}: Dist_P={d_p:.1f}, Dist_S={d_s:.1f}, Dash={d}")
                    
                    # Threshold for connection (e.g. 150px because line ends at relation node, not entity center)
                    # Relation is at 500. Person 300. Distance ~200.
                    # Line endpoints are roughly (500,350) and (350,250).
                    
                    if d_p < 200:
                        if d and d != "none" and d != "0" and d != "px":
                            p_dashed = True
                            print("-> Matches Person (Parent) and DASHED [OK]")
                        else:
                            print("-> Matches Person (Parent) but SOLID [FAIL]")

                    if d_s < 200:
                         if not d or d == "none" or d == "0":
                             s_solid = True
                             print("-> Matches Student (Child) and SOLID [OK]")
                         else:
                             print("-> Matches Student (Child) but DASHED [FAIL]")
                             
                except Exception as e:
                    print(f"Error checking line {i}: {e}")
            
            return p_dashed, s_solid

        # Step 12.5: Pre-Logout Visual Check
        print("\n--- Step 12.5: Pre-Logout Visual Check ---")
        pd, ss = verify_lines("Pre-Logout")
        if not pd: print("WARNING: Parent line not dashed BEFORE logout!")
        if not ss: print("WARNING: Child line not solid BEFORE logout!")

        # Step 13
        print("\n--- Step 13: Logout ---")
        driver.back() 
        time.sleep(2)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Logout')]").click()
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))

        # Step 14
        print("\n--- Step 14: Re-Login ---")
        driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(EMAIL)
        driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(PASSWORD)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]").click()
        
        mock = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        code = mock.text.split(":")[1].strip()
        driver.find_element(By.CSS_SELECTOR, "input[placeholder='123456']").send_keys(code)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()

        # Step 15
        print("\n--- Step 15: Open Project ---")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[text()='" + PROJECT_NAME + "']"))).click()
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))
        time.sleep(3)

        # Step 16
        print("\n--- Step 16: Visual Check ---")
        dashed, solid = False, False
        for i in range(5):
             dashed, solid = verify_lines(f"Post-Login Attempt {i+1}")
             if dashed and solid: break
             time.sleep(2)
            
        assert dashed, "Visual Check Failed: Parent line (to Person) not dashed."
        assert solid, "Visual Check Failed: Child line (to Student) not solid."

        print("\nTEST PASSED: Inheritance Diagram Test Complete.")

    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        driver.save_screenshot("fail_inherit.png")
        raise e
    finally:
        driver.quit()

if __name__ == "__main__":
    test_inheritance_diagram()
