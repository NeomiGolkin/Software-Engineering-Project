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

def generate_erd_description(diagram_id: str):
    """
    Implementation: List Entity Names with Attributes: ENTITY(_key_, attr1, attr2)
    """
    try:
        client = get_supabase_client()
        
        # 1. Fetch Entities
        entities_res = client.table("entities").select("*").eq("diagram_id", diagram_id).execute()
        entities = entities_res.data or []
        
        # 2. Fetch Attributes
        attrs_res = client.table("attributes").select("*").eq("diagram_id", diagram_id).execute()
        attributes = attrs_res.data or []
        
        # 3. Group Attributes by Entity ID
        # Format: { entity_id: [attr1, attr2...] }
        attrs_by_entity = {}
        for attr in attributes:
            e_id = attr["entity_id"]
            if e_id not in attrs_by_entity:
                attrs_by_entity[e_id] = []
            
            name = attr["name"]
            # FK Check: origin_entity_id not None
            if attr.get("origin_entity_id"):
                name = f"~{name}~"
                
            # PK Check
            if attr.get("is_key", False):
                name = f"_{name}_"
                
            attrs_by_entity[e_id].append(name)

        # 4. Process Special Attributes (Migrated / Identifiers)
        # Fetch necessary tables
        special_res = client.table("special_attributes").select("*").eq("diagram_id", diagram_id).execute()
        relation_links_res = client.table("relation_links").select("*").eq("diagram_id", diagram_id).execute()
        relations_res = client.table("relations").select("*").eq("diagram_id", diagram_id).execute()
        
        special_attrs = special_res.data or []
        links = {l["id"]: l for l in (relation_links_res.data or [])}
        rels = {r["id"]: r for r in (relations_res.data or [])}
        attr_map = {a["id"]: a for a in attributes}
        
        for sa in special_attrs:
            target_ent_id = sa["current_entity_id"]
            orig_attr_id = sa["original_attribute_id"]
            link_id = sa["relation_link_id"]
            
            # Lookup Attribute Name
            orig_attr = attr_map.get(orig_attr_id)
            if not orig_attr: continue
            attr_name = orig_attr["name"]
            
            # Special Attributes are ALWAYS FKs (because they are migrated)
            attr_name = f"~{attr_name}~"
            
            # Relation Logic to determine formatting (Is it ALSO a PK?)
            # Link -> Relation -> is_weak
            link = links.get(link_id)
            is_key_formatting = False
            
            if link:
                relation = rels.get(link["relation_id"])
                if relation and relation.get("is_weak", False):
                    is_key_formatting = True
            
            # Format PK
            final_name = f"_{attr_name}_" if is_key_formatting else attr_name
            
            # Add to list
            if target_ent_id not in attrs_by_entity:
                attrs_by_entity[target_ent_id] = []
            attrs_by_entity[target_ent_id].append(final_name)
            
        output = ""
        for ent in entities:
             ent_id = ent["id"]
             ent_name = ent["name"].upper()
             
             ent_attrs = attrs_by_entity.get(ent_id, [])
             
             attrs_str = ", ".join(ent_attrs)
             output += f"{ent_name}({attrs_str})\n"
             
        if not entities:
            output += "(No entities found)"
            
        # 5. Process Relations (Using migrated_attributes)
        for rel in relations_res.data or []:
            if rel.get("type") == "inheritance":
                continue

            migrated_data = rel.get("migrated_attributes")
            if not migrated_data:
                continue
            
            # Check for recursion
            # Get all links for this relation
            rel_links = [l for l in links.values() if l["relation_id"] == rel["id"]]
            entity_ids = [l["entity_id"] for l in rel_links]
            is_recursive = len(entity_ids) != len(set(entity_ids))

            # migrated_attributes is a List of Lists (Configurations)
            # We will generate a line for each configuration (usually just one)
            for config in migrated_data:
                rel_name = rel["name"].upper()
                display_attrs = []
                
                # A. Add Migrated Attributes (Keys from connected entities)
                for attr_obj in config:
                    name = attr_obj["attribute_name"]
                    
                    # If NOT recursive, strip the prefix (EntityName. or RoleName.)
                    if not is_recursive:
                        prefix = attr_obj.get("role_name") or attr_obj.get("source_entity_name")
                        if prefix and name.startswith(f"{prefix}."):
                            name = name[len(prefix)+1:]

                    if attr_obj.get("is_key"):
                        name = f"_{name}_"
                    display_attrs.append(name)
                    
                # B. Add Relation's Own Attributes
                # Fetch attributes belonging to this relation
                own_attrs = [a for a in attributes if a["entity_id"] == rel["id"]]
                for attr in own_attrs:
                    name = attr["name"]
                    if attr.get("is_key"): # Should not happen for own attrs usually, but good to support
                        name = f"_{name}_"
                    display_attrs.append(name)
                    
                # Generate Line
                attrs_str = ", ".join(display_attrs)
                output += f"{rel_name}({attrs_str})\n"

        return output
    except Exception as e:
        print(f"Error in generate_erd_description: {e}") # Log to backend terminal
        return f"System Error: {str(e)}"

def generate_sql_ddl(diagram_id: str):
    """
    Basic Implementation: 'CREATE TABLE' for each Entity Name.
    """
    try:
        client = get_supabase_client()
        response = client.table("entities").select("*").eq("diagram_id", diagram_id).execute()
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
