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
    Implementation: List Entity Names with Attributes: ENTITY(_key_, attr1, attr2)
    """
    try:
        client = get_supabase_client()
        
        # 1. Fetch Entities
        entities_res = client.table("entities").select("*").execute()
        entities = entities_res.data or []
        
        # 2. Fetch Attributes
        attrs_res = client.table("attributes").select("*").execute()
        attributes = attrs_res.data or []
        
        # 3. Group Attributes by Entity ID
        # Format: { entity_id: [attr1, attr2...] }
        attrs_by_entity = {}
        for attr in attributes:
            e_id = attr["entity_id"]
            if e_id not in attrs_by_entity:
                attrs_by_entity[e_id] = []
            attrs_by_entity[e_id].append(attr)
            
        output = ""
        for ent in entities:
             ent_id = ent["id"]
             ent_name = ent["name"].upper()
             
             ent_attrs = attrs_by_entity.get(ent_id, [])
             
             # Format attributes list
             formatted_attrs = []
             for attr in ent_attrs:
                 name = attr["name"]
                 # key logic: if is_key => _name_
                 if attr.get("is_key", False):
                     name = f"_{name}_"
                 formatted_attrs.append(name)
             
             attrs_str = ", ".join(formatted_attrs)
             output += f"{ent_name}({attrs_str})\n"
             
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
