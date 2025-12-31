from supabase import create_client, Client
import os
from dotenv import load_dotenv

# Load env variables (relying on main.py usually, but good to ensure here if run standalone)
load_dotenv()

SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
SUPABASE_KEY = os.getenv("VITE_SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("Warning: Missing Supabase credentials in logic.py")

supabase: Client = None

def get_supabase_client():
    global supabase
    if supabase: return supabase
    
    url = os.getenv("VITE_SUPABASE_URL")
    key = os.getenv("VITE_SUPABASE_KEY")
    if not url or not key:
        raise ValueError("Missing VITE_SUPABASE_URL or VITE_SUPABASE_KEY")
    
    supabase = create_client(url, key)
    return supabase

def generate_erd_description():
    """
    Basic Implementation: List all Entity Names in format ENTITY(Name)
    """
    try:
        client = get_supabase_client()
        response = client.table("entities").select("*").execute()
        entities = response.data or []
        
        output = ""
        for ent in entities:
             output += f"{ent['name'].upper()}()\n"
             
        if not entities:
            output += "(No entities found)"
            
        return output
    except Exception as e:
        print(f"Error in generate_erd_description: {e}") # Log to backend terminal
        return f"System Error: {str(e)}"

def generate_sql_ddl():
    """
    Basic Implementation: 'CREATE TABLE' for each Entity Name.
    """
    try:
        client = get_supabase_client()
        response = client.table("entities").select("*").execute()
        entities = response.data or []
        
        output = "-- SQL DDL --\n\n"
        for ent in entities:
            # Basic sanitization
            table_name = ent['name'].replace(" ", "_")
            output += f"CREATE TABLE {table_name} (\n    id UUID PRIMARY KEY\n);\n\n"
            
        if not entities:
            output += "-- No entities found --"
            
        return output
    except Exception as e:
        print(f"Error in generate_sql_ddl: {e}")
        return f"System Error: {str(e)}"
