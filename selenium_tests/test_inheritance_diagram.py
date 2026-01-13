import time
import os
import sys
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
load_dotenv(find_dotenv("../backend/.env"))

SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
SUPABASE_KEY = os.getenv("VITE_SUPABASE_KEY")

BASE_URL = "http://localhost:5173"
EMAIL = "test@gmail.com"
PASSWORD = "Password123!"
PROJECT_NAME = "Inheritance_Test"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def ensure_user_exists(driver, wait):
    """
    Ensures the user exists in Supabase. 
    If not, performs a quick registration flow via Selenium.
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
        print("Registration complete. User created.")
    except Exception as e:
        print(f"Failed to ensure user exists: {e}")
        raise e

def test_inheritance_diagram():
    print("Setting up Chrome Driver...")
    options = webdriver.ChromeOptions()
    # options.add_argument("--headless")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.maximize_window()
    wait = WebDriverWait(driver, 10)
    actions = ActionChains(driver)

    try:
        # Precondition check
        ensure_user_exists(driver, wait)

        # Step 1: Login
        print("\n--- Step 1: Login ---")
        driver.get(BASE_URL)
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
        print("Verifying Dashboard Access...")
        wait.until(EC.url_contains("/"))
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))

        # Check for existing project to clean up
        print("Checking for existing project to clean up...")
        try:
            delete_btns = driver.find_elements(By.XPATH, f"//div[contains(text(), '{PROJECT_NAME}')]/..//button[contains(text(), 'Delete')]")
            for btn in delete_btns:
                btn.click()
                time.sleep(0.5)
                try: 
                    driver.switch_to.alert.accept()
                except: pass
                time.sleep(1)
            print("Cleanup done.")
        except:
            pass

        # Step 2: New Project
        print("\n--- Step 2: Create Project ---")
        driver.find_element(By.XPATH, "//button[contains(text(), '+ New Project')]").click()
        alert = wait.until(EC.alert_is_present())
        alert.send_keys(PROJECT_NAME)
        alert.accept()
        
        print("Waiting for Canvas...")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))

        # Step 3: Drag Entity (Person)
        print("\n--- Step 3: Add Person Entity ---")
        
        def add_element(name, x, y):
            type_map = {
                "Entity": "entity",
                "Relation": "relation",
                "Inheritance": "inheritance",
                "ISA": "inheritance"
            }
            node_type = type_map.get(name, "entity")
            # If name is "ISA", treat as inheritance
            if name == "ISA": node_type = "inheritance"
            
            print(f"Adding element via JS: {node_type} at {x},{y}")
            driver.execute_script(f"if(window.addNode) window.addNode('{node_type}', {x}, {y}); else console.error('addNode not found');")
            time.sleep(1)

        # Step 3: Add Person Entity
        add_element("Entity", 300, 200)  

        # Wait for entity to appear on canvas
        print("Waiting for Entity to appear on canvas...")
        wait.until(lambda d: len(d.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")) >= 2)

        # Step 4: Rename to Person & Add ID
        print("\n--- Step 4: Rename to Person & Add Key ---")
        ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        person_ent = ents[-1] 
        
        # Rename
        actions.context_click(person_ent).perform()
        time.sleep(0.5)
        # Use a more generic xpath for menu items to be safe
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'שנה שם')]"))).click()
        wait.until(EC.alert_is_present())
        alert = driver.switch_to.alert
        alert.send_keys("Person")
        alert.accept()
        time.sleep(1)
        
        # Add Attribute
        person_ent = driver.find_element(By.XPATH, "//div[text()='Person']")
        actions.context_click(person_ent).perform()
        time.sleep(0.5)
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'הוסף תכונה')]"))).click()
        time.sleep(1)
        
        # Rename Attribute to ID
        attrs = driver.find_elements(By.XPATH, "//div[contains(text(), 'Attribute')]")
        attr = attrs[-1]
        actions.context_click(attr).perform()
        # Attribute rename is direct alert
        wait.until(EC.alert_is_present())
        alert = driver.switch_to.alert
        alert.send_keys("ID")
        alert.accept()
        time.sleep(1)
        
        # Make Key (Double Click)
        attr = driver.find_element(By.XPATH, "//div[text()='ID']")
        actions.double_click(attr).perform()
        time.sleep(1)

        # Step 5: Drag Entity (Student)
        print("\n--- Step 5: Add Student Entity ---")
        add_element("Entity", 600, 200) # Student
        
        # Rename to Student
        ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        student_ent = ents[-1]
        
        actions.context_click(student_ent).perform()
        time.sleep(0.5)
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'שנה שם')]"))).click()
        wait.until(EC.alert_is_present())
        alert = driver.switch_to.alert
        alert.send_keys("Student")
        alert.accept()
        time.sleep(1)

        # Step 6: Add Inheritance
        print("\n--- Step 6: Add Inheritance ---")
        try:
             add_element("Inheritance", 450, 300)
        except:
             print("Could not find 'Inheritance', trying 'ISA'...")
             add_element("ISA", 450, 300)

        time.sleep(2)
        
        # Find connection targets (Scope to Canvas to avoid Sidebar)
        canvas_container = driver.find_element(By.CLASS_NAME, "canvas-container")
        
        # Helper to find inside canvas
        def find_in_canvas(xpath):
            return canvas_container.find_element(By.XPATH, xpath)

        # Step 7: Connect Person -> Inheritance
        print("\n--- Step 7: Connect Person -> Inheritance ---")
        person_ent = find_in_canvas(".//div[text()='Person']")
        
        # Find Inheritance Node (Triangle + Text)
        # Use a flexible locator but ensure it's inside canvas
        inh_node = find_in_canvas(".//div[contains(text(), 'Inheritance') or contains(text(), 'ISA')]")
        
        # Helper to execute JS hooks
        def connect_nodes_js(rel_id, ent_id):
            print(f"Connecting Rel {rel_id} -> Ent {ent_id} via JS...")
            driver.execute_script("if(window.activateRelation) window.activateRelation(arguments[0])", rel_id)
            time.sleep(0.5)
            driver.execute_script("if(window.connectToEntity) window.connectToEntity(arguments[0])", ent_id)
            time.sleep(1)

        # Step 7: Connect Person -> Inheritance
        print("\n--- Step 7: Connect Person -> Inheritance ---")
        person_ent = find_in_canvas(".//div[text()='Person']")
        inh_node = find_in_canvas(".//div[contains(text(), 'Inheritance') or contains(text(), 'ISA')]")
        
        # Get IDs from data-id attribute (Added in Canvas.jsx for testing)
        # Note: 'find_in_canvas' returns the inner text div or wrapper?
        # The data-id is on the wrapper.
        # If xpath finds inner text div, we need parent?
        # Canvas render:
        # <div data-id=...> {content} </div>
        # find_in_canvas(".//div[text()='Person']") finds the wrapper directly?
        # Text is direct child: <div>Person</div>
        # Yes, find_in_canvas finds the wrapper for Person.
        # For Inheritance: Wrapper -> Inner Div (Triangle) -> Inner Div (Text).
        # find_in_canvas search for text finds the DEEPEST match?
        # If text is in inner div, it returns inner div.
        # We need to traverse up to find element with data-id.
        
        def get_data_id(element):
            # Try element itself
            did = element.get_attribute("data-id")
            if did: return did
            # Try parent
            try:
                parent = element.find_element(By.XPATH, "..")
                did = parent.get_attribute("data-id")
                if did: return did
                # Try grandparent
                grand = parent.find_element(By.XPATH, "..")
                return grand.get_attribute("data-id")
            except:
                return None

        person_id = get_data_id(person_ent)
        inh_id = get_data_id(inh_node)
        
        if not person_id or not inh_id:
            raise Exception(f"Could not get data-id. Person: {person_id}, Inh: {inh_id}")
            
        connect_nodes_js(inh_id, person_id)

        # Step 8: Connect Inheritance -> Student
        print("\n--- Step 8: Connect Inheritance -> Student ---")
        student_ent = find_in_canvas(".//div[text()='Student']")
        student_id = get_data_id(student_ent)
        
        if not student_id:
             raise Exception(f"Could not get data-id for Student")
             
        connect_nodes_js(inh_id, student_id)

        # Step 9: Backend Verification
        print("\n--- Step 9: Backend Verification ---")
        user_res = supabase.table("users").select("id").eq("email", EMAIL).execute()
        user_id = user_res.data[0]['id']
        diag_res = supabase.table("diagram_metadata").select("id").eq("user_id", user_id).order("created_at", desc=True).limit(1).execute()
        diagram_id = diag_res.data[0]['id']
        
        # Verify Entities
        ent_res = supabase.table("entities").select("*").eq("diagram_id", diagram_id).in_("name", ["Person", "Student"]).execute()
        assert len(ent_res.data) == 2, "Entities Person and Student not found in DB"
        
        # Verify ID Attribute (Image Step 12)
        person_id = next(e['id'] for e in ent_res.data if e['name'] == 'Person')
        attr_res = supabase.table("attributes").select("*").eq("entity_id", person_id).eq("name", "ID").execute()
        assert attr_res.data, "Attribute ID not found on Person"
        attr_data = attr_res.data[0]
        assert attr_data['is_key'] == True, "Attribute ID is not a Key"
        # Optional: Check origin_entity_id is null/None (per image requirement "origin_entity_id contains null")
        assert attr_data.get('origin_entity_id') is None, "Attribute origin_entity_id should be null"

        # Verify Inheritance Relation
        rel_res = supabase.table("relations").select("*").eq("diagram_id", diagram_id).execute()
        inh_rels = [r for r in rel_res.data if r['type'] == 'inheritance'] # Check type 'inheritance' specifically
        
        assert len(inh_rels) > 0, "Inheritance relation not found in DB"
        print(f"Inheritance relation found: {inh_rels[0]}")
        
        inh_id = inh_rels[0]['id']
        
        # Verify Links (Connections)
        links_res = supabase.table("relation_links").select("*").eq("relation_id", inh_id).execute()
        # Expect at least 2 links
        assert len(links_res.data) >= 2, "Inheritance should have at least 2 links (Parent, Child)"
        
        # Check connectivity
        linked_entities = [l['entity_id'] for l in links_res.data]
        student_id = next(e['id'] for e in ent_res.data if e['name'] == 'Student')
        
        assert person_id in linked_entities, "Person not linked to Inheritance"
        assert student_id in linked_entities, "Student not linked to Inheritance"
        
        # Step 10: Logout & Re-Login (Image Step 13-14)
        print("\n--- Step 10: Logout & Re-Login ---")
        driver.get(BASE_URL)
        time.sleep(2)
        
        # Check if we are already logged out (Login screen) or on Dashboard
        try:
             # Handle any lingering alerts
             try: driver.switch_to.alert.accept() 
             except: pass

             if len(driver.find_elements(By.XPATH, "//h2[contains(text(), 'Log In')]")) > 0:
                 print("Already on Login screen.")
             else:
                 print("On Dashboard (or other). Attempting Logout...")
                 wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Logout')]"))).click()
                 wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))
        except Exception as e:
             print(f"Logout flow exception: {e}")
             # If we failed to find Logout, maybe check if we are on login?
             if len(driver.find_elements(By.XPATH, "//h2[contains(text(), 'Log In')]")) == 0:
                 raise e
        
        driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(EMAIL)
        driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(PASSWORD)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]").click()
        
        mock_code_el = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        code = mock_code_el.text.split(":")[1].strip()
        driver.find_element(By.CSS_SELECTOR, "input[placeholder='123456']").send_keys(code)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()
        
        # Enter Project (Image Step 15)
        print("\n--- Step 11: Enter Project ---")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))
        driver.find_element(By.XPATH, f"//div[text()='{PROJECT_NAME}']").click()
        wait.until(EC.visibility_of_element_located((By.CLASS_NAME, "canvas-container")))
        
        # Visual Check (Image Step 16)
        print("\n--- Step 12: Visual Check ---")
        wait.until(EC.presence_of_element_located((By.XPATH, "//div[text()='Person']")))
        wait.until(EC.presence_of_element_located((By.XPATH, "//div[text()='Student']")))
        # Inheritance might be checked by text "Inheritance"
        wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'Inheritance')]")))
        
        print("\nTEST PASSED: Inheritance created and verified.")

    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        try:
            logs = driver.get_log('browser')
            print("\n--- BROWSER LOGS ---")
            for log in logs:
                print(log)
            print("----------------------\n")
        except:
             print("Could not retrieve browser logs.")
        
        driver.save_screenshot("test_inheritance_failed.png")
        raise e
    finally:
        driver.quit()

if __name__ == "__main__":
    test_inheritance_diagram()
