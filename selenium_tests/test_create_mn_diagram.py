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
PROJECT_NAME = "University_Model"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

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

def test_mn_diagram():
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
        
        # Correction: Placeholder is '123456'
        driver.find_element(By.CSS_SELECTOR, "input[placeholder='123456']").send_keys(code)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()
        
        # Verify Dashboard
        print("Verifying Dashboard Access...")
        wait.until(EC.url_contains("/"))
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))

        # Check for existing project to avoid duplicates (Cleanup)
        # Note: The user said "Step 2: Click New Project". 
        # But if we run this multiple times, we need to clean up first.
        print("Checking for existing project to clean up...")
        try:
            delete_btns = driver.find_elements(By.XPATH, f"//div[contains(text(), '{PROJECT_NAME}')]/..//button[contains(text(), 'Delete')]")
            for btn in delete_btns:
                btn.click()
                time.sleep(0.5)
                # Handle potential confirm alert
                try: 
                    driver.switch_to.alert.accept()
                except: pass
                time.sleep(1)
            print("Cleanup done.")
        except:
            pass

        # Step 2: New Project
        print("\n--- Step 2, 3: Create Project ---")
        driver.find_element(By.XPATH, "//button[contains(text(), '+ New Project')]").click()
        alert = wait.until(EC.alert_is_present())
        alert.send_keys(PROJECT_NAME)
        alert.accept()
        
        print("Waiting for Canvas...")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))

        # Step 4: Drag Entity x2
        print("\n--- Step 4: Add Entities ---")
        def drag_entity(x_off, y_off):
            try:
                # Find Sidebar item
                source = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'Entity')]")))
                actions.drag_and_drop_by_offset(source, x_off, y_off).perform()
                time.sleep(2) # Increased delay for rendering
            except Exception as e:
                print(f"Drag entity failed: {e}")

        drag_entity(250, 150) # Entity 1
        drag_entity(650, 150) # Entity 2

        # Wait for 2 entities on canvas
        # Note: Sidebar item is also 'Entity'. We might find 3 (1 sidebar + 2 canvas).
        # Adjust logic to find at least 2
        wait.until(lambda d: len(d.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")) >= 2)

        # Step 5, 6: Rename first to Student
        print("\n--- Step 5-6: Rename Student ---")
        # Get all 'Entity' items. Filter by those in Canvas (usually have position style or specific class)
        # For now, let's assume the last 2 are the new ones
        ents = driver.find_elements(By.XPATH, "//div[text()='Entity']")
        if not ents:
             # Fallback to contains if exact match failed
             ents = driver.find_elements(By.XPATH, "//div[contains(text(), 'Entity')]")
        
        # We expect at least one on canvas
        student_ent = ents[-1] # Take last one (newest) or first one on canvas?
        # Usually Sidebar is first in DOM, Canvas items appended later?
        # Let's try to pick one that is NOT the sidebar.
        # If we have 3, [Sidebar, Ent1, Ent2].
        student_ent = ents[1] if len(ents) > 1 else ents[0] 
        
        # Entity Rename: Context -> Menu -> Alert
        actions.context_click(student_ent).perform()
        time.sleep(1) 
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'שנה שם')]"))).click()
        wait.until(EC.alert_is_present())
        time.sleep(0.5)
        alert = driver.switch_to.alert
        alert.send_keys("Student")
        alert.accept()
        time.sleep(1)
        
        # Step 7, 8, 9: Student Attributes
        print("\n--- Step 7-9: Student Attributes ---")
        student_ent = driver.find_element(By.XPATH, "//div[text()='Student']")
        actions.context_click(student_ent).perform()
        time.sleep(1) # Menu Open
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'הוסף תכונה')]"))).click()
        
        time.sleep(1) # Wait for attribute creation
        
        # Rename Attribute
        # Attribute Rename: Context -> DIRECT Alert
        attrs = driver.find_elements(By.XPATH, "//div[text()='Attribute']")
        if not attrs:
             raise Exception("Attribute not created!")
        attr = attrs[-1]
        
        actions.context_click(attr).perform()
        # Direct Alert for Attribute
        wait.until(EC.alert_is_present())
        time.sleep(0.5)
        alert = driver.switch_to.alert
        alert.send_keys("StudentID")
        alert.accept()
        time.sleep(1)
        
        # PK
        attr = driver.find_element(By.XPATH, "//div[text()='StudentID']")
        actions.double_click(attr).perform()
        time.sleep(1)
        
        # Step 10: Course Entity
        # Step 10: Course Entity
        print("\n--- Step 10: Course Entity & Attributes ---")
        # Second entity is named "Entity2" by default
        # Use contains because sometimes it might represent differently
        course_ent = driver.find_element(By.XPATH, "//div[contains(text(), 'Entity2')]")
        
        # Entity Rename
        actions.context_click(course_ent).perform()
        time.sleep(1)
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'שנה שם')]"))).click()
        wait.until(EC.alert_is_present())
        time.sleep(0.5)
        alert = driver.switch_to.alert
        alert.send_keys("Course")
        alert.accept()
        time.sleep(1)
        
        # Attributes
        course_ent = driver.find_element(By.XPATH, "//div[text()='Course']")
        actions.context_click(course_ent).perform()
        time.sleep(1)
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'הוסף תכונה')]"))).click()
        
        time.sleep(1) # Wait for attribute
        
        attrs = driver.find_elements(By.XPATH, "//div[text()='Attribute']")
        attr = attrs[-1]
        
        # Attribute Rename: Direct Alert
        actions.context_click(attr).perform()
        wait.until(EC.alert_is_present())
        time.sleep(0.5)
        alert = driver.switch_to.alert
        alert.send_keys("CourseID")
        alert.accept()
        time.sleep(1)
        
        attr = driver.find_element(By.XPATH, "//div[text()='CourseID']")
        actions.double_click(attr).perform()
        time.sleep(1)

        # Step 11: Drag Relation
        print("\n--- Step 11: Add Relation ---")
        source = driver.find_element(By.XPATH, "//div[contains(text(), 'Relation')]")
        actions.drag_and_drop_by_offset(source, 400, 250).perform()
        time.sleep(1)

        # Step 12: Rename Registration
        print("\n--- Step 12: Rename Relation ---")
        rel = driver.find_element(By.XPATH, "//div[text()='Relation']")
        
        # Relation Rename: Context -> Menu -> Alert
        actions.context_click(rel).perform()
        time.sleep(1)
        wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'שנה שם')]"))).click()
        
        wait.until(EC.alert_is_present())
        time.sleep(0.5)
        alert = driver.switch_to.alert
        alert.send_keys("Registration")
        alert.accept()
        time.sleep(1)

        # Step 13, 14: Connect
        print("\n--- Step 13-14: Connect ---")
        
        # Connect Student
        # Find elements fresh
        reg_rel = driver.find_element(By.XPATH, "//div[text()='Registration']")
        student_ent = driver.find_element(By.XPATH, "//div[text()='Student']")
        
        print("Connecting Registration -> Student")
        reg_rel.click()
        time.sleep(1)
        student_ent.click()
        time.sleep(2)
        
        # Deselect everything by clicking safely on the body background
        print("Resetting selection...")
        body = driver.find_element(By.TAG_NAME, 'body')
        actions.move_to_element_with_offset(body, 10, 10).click().perform()
        time.sleep(1)

        # Connect Course
        reg_rel = driver.find_element(By.XPATH, "//div[text()='Registration']")
        course_ent = driver.find_element(By.XPATH, "//div[text()='Course']")
        
        print("Connecting Registration -> Course")
        # Use ActionChains with pauses to simulate deliberate human click
        actions.move_to_element(reg_rel).pause(0.5).click().pause(0.5).perform()
        time.sleep(1) # Wait for connect mode
        actions.move_to_element(course_ent).pause(0.5).click().pause(0.5).perform()
        time.sleep(4)

        # Step 15-17: Verification
        print("\n--- Step 15-17: Backend Verification ---")
        # Fetch IDs
        user_res = supabase.table("users").select("id").eq("email", EMAIL).execute()
        user_id = user_res.data[0]['id']
        diag_res = supabase.table("diagram_metadata").select("id").eq("user_id", user_id).order("created_at", desc=True).limit(1).execute()
        diagram_id = diag_res.data[0]['id']
        
        # 1. Verify Entities
        print("Verifying Entities in DB...")
        ent_res = supabase.table("entities").select("*").eq("diagram_id", diagram_id).in_("name", ["Student", "Course"]).execute()
        found_names = [e['name'] for e in ent_res.data]
        assert len(ent_res.data) == 2, f"Expected 2 entities (Student, Course), found: {found_names}"

        # 2. Verify Attributes
        print("Verifying Attributes in DB...")
        # Get entity IDs to be precise
        student_id = next(e['id'] for e in ent_res.data if e['name'] == 'Student')
        course_id = next(e['id'] for e in ent_res.data if e['name'] == 'Course')
        
        attr_res = supabase.table("attributes").select("*").in_("entity_id", [student_id, course_id]).execute()
        attr_names = [a['name'] for a in attr_res.data]
        assert "StudentID" in attr_names, "Missing StudentID attribute"
        assert "CourseID" in attr_names, "Missing CourseID attribute"

        # 3. Relations
        print("Verifying Relations in DB...")
        rel_res = supabase.table("relations").select("*").eq("diagram_id", diagram_id).eq("name", "Registration").execute()
        relation = rel_res.data[0]
        migrated = relation.get("migrated_attributes")
        print(f"Migrated Attributes: {migrated}")
        
        assert migrated and len(migrated) > 0, "Migrated attributes missing"
        config = migrated[0]
        
        # Validate keys exist
        # Keys might be "Student.StudentID" or "Student:StudentID" or just name depending on logic?
        # Code logic: `{prefix}.{name}`.
        keys_found = [item['attribute_name'] for item in config if item['is_key']]
        print(f"Keys found in Relation: {keys_found}")
        
        # We need StudentID and CourseID (checking partial match)
        has_student = any("StudentID" in k for k in keys_found)
        has_course = any("CourseID" in k for k in keys_found)
        assert has_student and has_course, f"Missing keys in relation! Found: {keys_found}"

        # Step 18: Logout
        print("\n--- Step 18: Logout ---")
        driver.back()
        time.sleep(2) # Wait for page load
        
        driver.find_element(By.XPATH, "//button[contains(text(), 'Logout')]").click()
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h2[contains(text(), 'Log In')]")))

        # Step 19: Re-Login
        print("\n--- Step 19: Re-Login ---")
        driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(EMAIL)
        driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(PASSWORD)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Next')]").click()
        
        mock_code_el = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Mock Code:')]")))
        code = mock_code_el.text.split(":")[1].strip()
        driver.find_element(By.CSS_SELECTOR, "input[placeholder='123456']").send_keys(code)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Verify')]").click()

        # Step 20: Check Project existence
        print("\n--- Step 20: Project Exists ---")
        wait.until(EC.visibility_of_element_located((By.XPATH, "//h1[contains(text(), 'ERD Projects')]")))
        wait.until(EC.visibility_of_element_located((By.XPATH, f"//div[text()='{PROJECT_NAME}']")))

        # Step 21: Enter Project
        print("\n--- Step 21: Enter Project ---")
        driver.find_element(By.XPATH, f"//div[text()='{PROJECT_NAME}']").click()
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'ERD Canvas')]")))

        # Step 22: Visual Check
        print("\n--- Step 22: Visual Check ---")
        wait.until(EC.presence_of_element_located((By.XPATH, "//div[text()='Student']")))
        wait.until(EC.presence_of_element_located((By.XPATH, "//div[text()='Course']")))
        wait.until(EC.presence_of_element_located((By.XPATH, "//div[text()='Registration']")))
        time.sleep(3) 
        print("\nTEST PASSED: Full flow completed successfully.")

    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        driver.save_screenshot("test_failed.png")
        raise e
    finally:
        driver.quit()

if __name__ == "__main__":
    test_mn_diagram()
