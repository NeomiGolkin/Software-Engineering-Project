from supabase import create_client, Client
import os
from dotenv import load_dotenv

load_dotenv()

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

def generate_sql_ddl(diagram_id: str):
    """
    Generates SQL Create Table statements from the ERD.
    Step 1: Entities and IDs.
    Step 2: Attributes and Foreign Keys.
    """
    try:
        client = get_supabase_client()
        
        # Fetch entities
        ent_res = client.table("entities").select("*").eq("diagram_id", diagram_id).execute()
        entities = ent_res.data or []
        
        # Fetch attributes
        attr_res = client.table("attributes").select("*").eq("diagram_id", diagram_id).execute()
        attributes = attr_res.data or []
        
        # Map Entity ID -> sanitized Table Name
        ent_map = {e["id"]: e["name"].strip().replace(" ", "_").upper() for e in entities}
        
        # Fetch necessary tables for Special Attributes
        special_res = client.table("special_attributes").select("*").eq("diagram_id", diagram_id).execute()
        relation_links_res = client.table("relation_links").select("*").eq("diagram_id", diagram_id).execute()
        relations_res = client.table("relations").select("*").eq("diagram_id", diagram_id).execute()
        
        special_attrs = special_res.data or []
        links = {l["id"]: l for l in (relation_links_res.data or [])}
        rels = {r["id"]: r for r in (relations_res.data or [])}
        # Attribute map for looking up names and origin entities
        attr_map = {a["id"]: a for a in attributes}
        
        # Group special attrs by target entity
        special_by_entity = {}
        for sa in special_attrs:
            t_id = sa["current_entity_id"]
            if t_id not in special_by_entity:
                special_by_entity[t_id] = []
            special_by_entity[t_id].append(sa)

        # Group regular attributes by entity
        attrs_by_entity = {}
        for attr in attributes:
            e_id = attr["entity_id"]
            if e_id not in attrs_by_entity:
                attrs_by_entity[e_id] = []
            attrs_by_entity[e_id].append(attr)

        output = "-- SQL DDL (Generated from ERD) --\n"
        output += "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";\n\n"
        
        for ent in entities:
            table_name = ent_map[ent["id"]]
            ent_attrs = attrs_by_entity.get(ent["id"], [])
            ent_special = special_by_entity.get(ent["id"], [])
            
            output += f"CREATE TABLE {table_name} (\n"
            output += f"    id UUID PRIMARY KEY DEFAULT uuid_generate_v4()"
            
            # 1. Regular Attributes
            for attr in ent_attrs:
                col_name = attr["name"].strip().replace(" ", "_").lower()
                origin_id = attr.get("origin_entity_id")
                is_key = attr.get("is_key")
                
                line = f",\n    {col_name}"
                
                if origin_id and origin_id in ent_map:
                    origin_table = ent_map[origin_id]
                    line += f" UUID REFERENCES {origin_table}(id)"
                else:
                    line += " VARCHAR(255)"
                
                if is_key:
                    if ent.get("is_weak", False):
                         line += " NOT NULL"
                    else:
                         line += " UNIQUE NOT NULL"
                output += line
            
            # 2. Special Attributes (Migrated FKs)
            for sa in ent_special:
                orig_attr_id = sa["original_attribute_id"]
                link_id = sa["relation_link_id"]
                
                orig_attr = attr_map.get(orig_attr_id)
                if not orig_attr: continue
                
                col_name = orig_attr["name"].strip().replace(" ", "_").lower()
                
                # Determine Origin Table for Reference
                origin_ent_id = orig_attr["entity_id"]
                origin_table = ent_map.get(origin_ent_id, "UNKNOWN_TABLE")
                
                line = f",\n    {col_name} UUID REFERENCES {origin_table}(id)"
                
                # Check Weakness
                link = links.get(link_id)
                is_weak_rel = False
                if link:
                    relation = rels.get(link["relation_id"])
                    if relation and relation.get("is_weak", False):
                        is_weak_rel = True
                
                if is_weak_rel:
                    line += " UNIQUE NOT NULL"
                
                output += line

            output += f"\n);\n\n"
            
            output += f"\n);\n\n"
            
        if not entities:
            output += "-- No entities found --\n\n"

        # Step 3: Relations (M:N Junction Tables)
        # Fetch Relations
        rel_res = client.table("relations").select("*").execute()
        relations = rel_res.data or []
        
        output += "-- Relations (Junction Tables) --\n\n"
        
        for rel in relations:
            # Filter Exclusions
            if rel["type"] == "inheritance": continue
            if rel.get("is_weak", False): continue
            
            # Sanitization
            table_name = rel['name'].strip().replace(" ", "_").upper()
            
            output += f"CREATE TABLE {table_name} (\n"
            output += f"    id UUID PRIMARY KEY DEFAULT uuid_generate_v4()"
            
            # A. Migrated Attributes (FKs from connected entities)
            migrated_data = rel.get("migrated_attributes")
            # Structure: [[{attr1}, {attr2}], [option2...]]
            # We take the first configuration [0] as the active one.
            if migrated_data and isinstance(migrated_data, list) and len(migrated_data) > 0:
                active_config = migrated_data[0]
                
                for item in active_config:
                    # Item keys: attribute_name, source_entity_id, is_key, etc.
                    raw_name = item.get("attribute_name", "unknown")
                    # Sanitize: "Student.id" -> "student_id" or keep as is? 
                    # Usually "Student.id" is not valid SQL col name without quotes.
                    # Let's replace dot with underscore.
                    col_name = raw_name.replace(".", "_").strip().lower()
                    
                    source_id = item.get("source_entity_id")
                    item_is_key = item.get("is_key", False)
                    
                    line = f",\n    {col_name} UUID"
                    
                    # Reference
                    if source_id and source_id in ent_map:
                         origin_table = ent_map[source_id]
                         line += f" REFERENCES {origin_table}(id)"
                         
                    # Constraints
                    if item_is_key:
                        line += " UNIQUE NOT NULL"
                    
                    output += line

            # B. Own Attributes (attributes connected directly to the relation)
            rel_own_attrs = attrs_by_entity.get(rel["id"], [])
            for attr in rel_own_attrs:
                col_name = attr["name"].strip().replace(" ", "_").lower()
                # Own attributes of a relation are usually descriptive (e.g. date, grade).
                # They are NOT Foreign Keys (those are in migrated).
                # They are NOT Primary Keys of the junction table usually (PK is the pair of FKs).
                
                line = f",\n    {col_name} VARCHAR(255)"
                
                # If user marked 'is_key' on the relation attribute itself?
                # It's rare for a non-identifying attribute to be a key in M:N, but let's support NOT NULL.
                if attr.get("is_key"):
                     line += " NOT NULL"
                
                output += line

            output += f"\n);\n\n"
            
        return output

    except Exception as e:
        print(f"Error in generate_sql_ddl: {e}")
        return f"System Error: {str(e)}"
