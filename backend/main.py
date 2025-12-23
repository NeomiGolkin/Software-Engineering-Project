from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client, Client
import os
from dotenv import load_dotenv
from typing import List, Optional, Dict, Any

# טענת משתני סביבה מקובץ .env
load_dotenv()  # טוען משתני סביבה מקובץ .env

# ====================
# חיבור ל-Supabase
# ====================
SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
SUPABASE_KEY = os.getenv("VITE_SUPABASE_KEY")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("Missing VITE_SUPABASE_URL or VITE_SUPABASE_KEY in environment")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

app = FastAPI()

# ====================
# CORS - לאפשר חיבור מה-frontend
# ====================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # אפשר לצמצם לכתובת של ה-frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====================
# מודלים (Pydantic)
# ====================
class Entity(BaseModel):
    id: str | None = None
    name: str
    is_weak: bool = False
    x: float
    y: float


class Attribute(BaseModel):
    id: str | None = None
    entity_id: str
    name: str
    is_key: bool = False
    origin_entity_id: str | None = None  # Track inheritance source
    x: float
    y: float


class Relation(BaseModel):
    """
    המעויין עצמו - קשר ERD על הקנבס
    Strict Schema:
    id, name, x, y, type, is_weak, connected_entities_count, migrated_attributes, connected_entity_ids
    """
    id: str | None = None
    name: str
    x: float
    y: float
    type: str = "relation"  # 'relation' or 'inheritance'
    is_weak: bool = False
    connected_entities_count: int = 0
    migrated_attributes: List[List[Dict[str, Any]]] = [] # List of Lists (Configurations)
    connected_entity_ids: List[str] = [] # List of connected entity IDs


class RelationLink(BaseModel):
    """
    חיבור בין מעויין לישות אחת
    """
    id: str | None = None
    relation_id: str
    entity_id: str
    link_type: str = "solid"  # 'solid', 'dashed', 'triangle', 'circle'


# ====================
# Helper: Recalculate Migrated Attributes
# ====================
def recalculate_migrated_attributes(relation_id: str):
    """
    Recalculates 'migrated_attributes', 'connected_entities_count', and 'connected_entity_ids' for a relation.
    Optimized to use batch queries.
    Supports Triangle Arrow Logic (1:N) and Multiple Configurations.
    """
    print(f"--- [DEBUG] Recalculating for Relation {relation_id} ---")
    try:
        # 1. Get all connected entities via links
        links_res = supabase.table("relation_links").select("*").eq("relation_id", relation_id).execute()
        links = links_res.data or []
        
        if not links:
            # No connections, clear everything
            supabase.table("relations").update({
                "migrated_attributes": [],
                "connected_entities_count": 0,
                "connected_entity_ids": []
            }).eq("id", relation_id).execute()
            return

        entity_ids = [link["entity_id"] for link in links]
        
        # 2. Fetch ALL Entity Names in one query
        ents_res = supabase.table("entities").select("id, name").in_("id", entity_ids).execute()
        entities_map = {e["id"]: e["name"] for e in ents_res.data or []}
        
        # 3. Fetch ALL Key Attributes for these entities in one query
        attrs_res = supabase.table("attributes").select("*").in_("entity_id", entity_ids).eq("is_key", True).execute()
        all_keys = attrs_res.data or []
        
        # 4. Identify Link Types
        triangle_links = [l for l in links if l.get("link_type") == "triangle"]
        solid_links = [l for l in links if l.get("link_type") != "triangle"] # Treat 'circle' or others as solid/key for now unless specified otherwise
        
        print(f"--- [DEBUG] Found {len(triangle_links)} triangle links and {len(solid_links)} solid links ---")

        # Helper to build a configuration
        def build_config(key_entity_ids: set):
            config = []
            for ent_id in entity_ids:
                entity_name = entities_map.get(ent_id)
                if not entity_name:
                    continue
                
                # Filter keys for this entity
                entity_keys = [k for k in all_keys if k["entity_id"] == ent_id]
                
                is_key_source = ent_id in key_entity_ids
                
                for k in entity_keys:
                    config.append({
                        "attribute_name": k["name"],
                        "source_entity_name": entity_name,
                        "source_entity_id": ent_id,
                        "is_key": is_key_source
                    })
            return config

        configurations = []
        
        # Logic:
        # 1. Solid links are ALWAYS keys.
        # 2. Triangle links:
        #    - If 0 triangles: Single config (All solids are keys).
        #    - If 1 triangle: Single config (Solid=Key, Triangle=NotKey).
        #    - If >1 triangles: Multiple configs. Each triangle gets a turn being a Key?
        #      User said: "Option A: A is key... Option B: B is key".
        
        solid_entity_ids = {l["entity_id"] for l in solid_links}
        
        if len(triangle_links) <= 1:
            # Single Configuration
            # If 1 triangle, it is NOT a key (so only solids are keys).
            # If 0 triangles, only solids are keys (which is all of them).
            config = build_config(solid_entity_ids)
            configurations.append(config)
        else:
            # Multiple Triangles -> Multiple Configurations
            # For each triangle, generate a config where IT is a key (along with solids)
            for t_link in triangle_links:
                current_keys = solid_entity_ids.copy()
                current_keys.add(t_link["entity_id"])
                configurations.append(build_config(current_keys))
        
        # 5. Update the relation table
        print(f"--- [DEBUG] Updating relation {relation_id} with {len(configurations)} configurations ---")
        print(f"--- [DEBUG] Configs: {configurations} ---") # Uncomment for verbose logging
        supabase.table("relations").update({
            "migrated_attributes": configurations,
            "connected_entities_count": len(links),
            "connected_entity_ids": entity_ids
        }).eq("id", relation_id).execute()
        
        print(f"--- [LOG] Updated migrated_attributes for relation {relation_id} ---")

    except Exception as e:
        print(f"--- [LOG] Error recalculating migrated attributes: {e} ---")


# ====================
# Helper: Sync Inheritance (Parent -> Child Keys)
# ====================
def sync_inheritance(relation_id: str):
    """
    Handles logic for Inheritance Triangles.
    1. Identify Parent (link_type='dashed').
    2. Identify Children (link_type='solid').
    3. Copy Parent's PKs to Children as FKs (with origin_entity_id).
    """
    print(f"--- [DEBUG] Syncing Inheritance for Node {relation_id} ---")
    try:
        # 1. Check if this is an inheritance node
        rel_res = supabase.table("relations").select("type").eq("id", relation_id).execute()
        if not rel_res.data or rel_res.data[0]["type"] != "inheritance":
            return

        # 2. Get all links
        links_res = supabase.table("relation_links").select("*").eq("relation_id", relation_id).execute()
        links = links_res.data or []

        parent_links = [l for l in links if l["link_type"] == "dashed"]
        child_links = [l for l in links if l["link_type"] == "solid"]

        if not parent_links:
            # If no parent in THIS relation, we still need to run cleanup for all children
            # because they might have orphaned attributes from this previous parent.
            for link in links:
                if link["link_type"] == "solid":
                   cleanup_orphaned_attributes(link["entity_id"])
            return

        # We assume ONE parent for now (single inheritance per triangle)
        if len(parent_links) != 1:
            print("--- [LOG] Inheritance requires exactly one parent (dashed line) ---")
            return

        parent_id = parent_links[0]["entity_id"]
        
        # 3. Get Parent's Keys
        parent_keys_res = supabase.table("attributes").select("*").eq("entity_id", parent_id).eq("is_key", True).execute()
        parent_keys = parent_keys_res.data or []

        # 4. Propagate to Children (Full Sync: Insert Missing, Delete Orphans)
        for child_link in child_links:
            child_id = child_link["entity_id"]
            
            # A. Get current state
            parent_key_names = {pk["name"] for pk in parent_keys}
            
            # Get child's inherited attributes FROM THIS PARENT
            child_inherited_res = supabase.table("attributes").select("*").eq("entity_id", child_id).eq("origin_entity_id", parent_id).execute()
            child_inherited = child_inherited_res.data or []
            child_inherited_names = {a["name"] for a in child_inherited}

            # B. Calculate Diff
            to_insert = parent_key_names - child_inherited_names
            to_delete = child_inherited_names - parent_key_names

            # C. Execute Deletes (Handles Rename Old & Delete)
            for name in to_delete:
                print(f"--- [LOG] Removing outdated inherited attribute {name} from {child_id} ---")
                supabase.table("attributes").delete().eq("entity_id", child_id).eq("origin_entity_id", parent_id).eq("name", name).execute()

            # D. Execute Inserts (Handles Rename New & Create)
            for name in to_insert:
                print(f"--- [LOG] Inheriting {name} from {parent_id} to {child_id} ---")
                supabase.table("attributes").insert({
                    "entity_id": child_id,
                    "name": name,
                    "is_key": True,
                    "origin_entity_id": parent_id,
                    "x": 0,
                    "y": 0
                }).execute()

            # E. Recursive Propagate
            # If we made changes (insert or delete), we must trigger sync for any relations where THIS child is a parent.
            if to_insert or to_delete:
                print(f"--- [LOG] Triggering recursive sync for child {child_id} ---")
                # Find relations where child_id is connected as dashed
                child_as_parent_links = supabase.table("relation_links").select("relation_id").eq("entity_id", child_id).eq("link_type", "dashed").execute()
                for l in (child_as_parent_links.data or []):
                    sync_inheritance(l["relation_id"]) # Recursion

            # F. Global Cleanup (Safety net)
            cleanup_orphaned_attributes(child_id)

    except Exception as e:
        print(f"--- [LOG] Error syncing inheritance: {e} ---")


def cleanup_orphaned_attributes(child_id: str):
    """
    Checks all inherited attributes of the child.
    If the 'origin_entity_id' is no longer a valid parent (via ANY inheritance triangle),
    delete the attribute.
    """
    print(f"--- [DEBUG] Cleaning up orphans for {child_id} ---")
    try:
        # Get inherited attributes
        attrs_res = supabase.table("attributes").select("*").eq("entity_id", child_id).not_.is_("origin_entity_id", "null").execute()
        inherited_attrs = attrs_res.data or []

        for attr in inherited_attrs:
            origin_id = attr["origin_entity_id"]
            
            # Check if there is a valid path from origin_id to child_id
            # Path exists if: 
            # Exists Relation R where R.type='inheritance' 
            # AND R has link(entity_id=origin_id, link_type='dashed')
            # AND R has link(entity_id=child_id, link_type='solid')
            
            # We can query all links involving the child and inheritance
            # This might be more efficient than querying for every attribute if they share origins.
            
            # 1. Get all inheritance relations this child is connected to as 'solid'
            my_links = supabase.table("relation_links").select("relation_id").eq("entity_id", child_id).eq("link_type", "solid").execute()
            my_relation_ids = [l["relation_id"] for l in (my_links.data or [])]
            
            if not my_relation_ids:
                # No inheritance relations at all -> delete all inherited
                print(f"--- [LOG] Removing orphaned attribute {attr['name']} (no inheritance context) ---")
                supabase.table("attributes").delete().eq("id", attr["id"]).execute()
                continue

            # 2. Check if any of these relations has the origin as 'dashed'
            # (We could optimize this query, but loop is okay for small scale)
            is_valid_parent = False
            for r_id in my_relation_ids:
                # Check if relation is inheritance
                rel_info = supabase.table("relations").select("type").eq("id", r_id).execute()
                if not rel_info.data or rel_info.data[0]["type"] != "inheritance":
                    continue
                
                # Check if origin is connected as dashed
                parent_check = supabase.table("relation_links").select("*").eq("relation_id", r_id).eq("entity_id", origin_id).eq("link_type", "dashed").execute()
                if parent_check.data:
                    is_valid_parent = True
                    break
            
            if not is_valid_parent:
                print(f"--- [LOG] Removing orphaned attribute {attr['name']} (parent connection broken) ---")
                supabase.table("attributes").delete().eq("id", attr["id"]).execute()

    except Exception as e:
        print(f"--- [LOG] Error in cleanup: {e} ---")


# ====================
# Helper: Update Connected Keys for Entity Changes
# ====================
def update_connected_relations_for_entity(entity_id: str):
    """
    When an entity's attributes change (specifically keys), 
    we need to update 'migrated_attributes' in all connected relations.
    """
    print(f"--- [DEBUG] Updating connected relations for Entity {entity_id} ---")
    try:
        links_res = supabase.table("relation_links").select("relation_id").eq("entity_id", entity_id).execute()
        links = links_res.data or []
        print(f"--- [DEBUG] Entity {entity_id} is connected to {len(links)} relations ---")
        
        for link in links:
            recalculate_migrated_attributes(link["relation_id"])
            sync_inheritance(link["relation_id"])
            
    except Exception as e:
        print(f"--- [LOG] Error updating connected relations for entity {entity_id}: {e} ---")


# ====================
# Helper: Sync Relation Attributes (Own Attributes)
# ====================
# Note: The user's strict schema didn't explicitly mention where to store the relation's OWN attributes 
# (like "date" on "EnrollsIn"). 
# However, the user said: "בעמודה הזאת *לא* נשמור את התכונות של הקשר עצמו, הן תשמרנה בטבלת תכונות הרגילה."
# So we don't need a special column for them in 'relation' table unless requested.
# The previous 'attributes_metadata' and 'attribute_count' might be redundant or separate.
# I will keep 'sync_relation_attributes' but it won't write to 'relation' table unless we add those columns back.
# The user's JSON example DOES NOT show 'attributes_metadata' or 'attribute_count'.
# I will assume we ONLY stick to the strict schema provided.
# But wait, the user previously asked for "attribute_count". 
# The new prompt says "Final Schema Specifications" and lists specific columns.
# It does NOT list 'attribute_count' (it lists 'connected_entities_count').
# It does NOT list 'attributes_metadata'.
# I will strictly follow the NEW schema. 
# If the frontend needs relation attributes, it can fetch them from 'attributes' table using entity_id=relation_id.


# ====================
# נתיבים - Entities
# ====================
@app.get("/entities")
def get_entities():
    response = supabase.table("entities").select("*").execute()
    return response.data


@app.post("/entities")
def create_entity(entity: Entity):
    print(f"--- [LOG] Creating Entity: {entity.name} at ({entity.x}, {entity.y}) ---")
    try:
        response = supabase.table("entities").insert({
            "name": entity.name,
            "is_weak": entity.is_weak,
            "x": entity.x,
            "y": entity.y
        }).execute()
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to insert entity")
        
        # New entity has no attributes, so no inheritance sync needed yet.
        return response.data[0]
    except Exception as e:
        print(f"--- [LOG] CRITICAL ERROR in create_entity: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/entities/{entity_id}")
def update_entity(entity_id: str, entity: Entity):
    response = supabase.table("entities").update({
        "name": entity.name,
        "is_weak": entity.is_weak,
        "x": entity.x,
        "y": entity.y
    }).eq("id", entity_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Entity not found")
    return response.data[0]


@app.delete("/entities")
def delete_all_entities():
    print("--- [LOG] Deleting ALL entities, attributes and relations ---")
    try:
        supabase.table("entities").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass
    try:
        supabase.table("attributes").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass
    try:
        supabase.table("relation_links").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass
    try:
        supabase.table("relations").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass
    
    # Cleanup old tables if they exist
    try:
        supabase.table("relation_nodes").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass

    return {"message": "Deleted all data."}


# ====================
# Attributes
# ====================
@app.get("/attributes")
def get_attributes():
    response = supabase.table("attributes").select("*").execute()
    return response.data


@app.post("/attributes")
def create_attribute(attribute: Attribute):
    response = supabase.table("attributes").insert({
        "entity_id": attribute.entity_id,
        "name": attribute.name,
        "is_key": attribute.is_key,
        "x": attribute.x,
        "y": attribute.y,
        "origin_entity_id": attribute.origin_entity_id
    }).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to insert attribute")
    
    created_attr = response.data[0]
    
    # If it's a key (or became one), update connected relations
    if attribute.is_key:
        update_connected_relations_for_entity(attribute.entity_id)
        # Also trigger inheritance sync if this entity is a Parent
        # We need to find if this entity is connected to any Inheritance node as a Parent
        # This is expensive to check every time. Ideally we'd know.
        # For now, let's just check connected links.
        links_res = supabase.table("relation_links").select("relation_id, link_type").eq("entity_id", attribute.entity_id).execute()
        for l in (links_res.data or []):
            if l.get("link_type") == "dashed":
                sync_inheritance(l["relation_id"])
    
    return created_attr


@app.put("/attributes/{attribute_id}")
def update_attribute(attribute_id: str, attribute: Attribute):
    response = supabase.table("attributes").update({
        "name": attribute.name,
        "is_key": attribute.is_key,
        "x": attribute.x,
        "y": attribute.y,
        "origin_entity_id": attribute.origin_entity_id
    }).eq("id", attribute_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Attribute not found")
    
    # Update connected relations (in case is_key changed)
    update_connected_relations_for_entity(attribute.entity_id)

    return response.data[0]


@app.delete("/attributes/{attribute_id}")
def delete_attribute(attribute_id: str):
    attr_res = supabase.table("attributes").select("entity_id", "is_key").eq("id", attribute_id).execute()
    entity_id = None
    was_key = False
    if attr_res.data:
        entity_id = attr_res.data[0]["entity_id"]
        was_key = attr_res.data[0]["is_key"]

    response = supabase.table("attributes").delete().eq("id", attribute_id).execute()
    
    if entity_id and was_key:
        update_connected_relations_for_entity(entity_id)

    return {"message": "Attribute deleted"}


# ====================
# נתיבים - Relation (הטבלה החדשה)
# ====================
# Note: Frontend might still be calling /relation-nodes. We can keep the endpoint name 
# but interact with 'relation' table.
@app.get("/relation-nodes")
def get_relations():
    response = supabase.table("relations").select("*").execute()
    return response.data


@app.post("/relation-nodes")
def create_relation(node: Relation):
    try:
        # Initialize with empty list and 0 count
        response = supabase.table("relations").insert({
            "name": node.name,
            "x": node.x,
            "y": node.y,
            "type": node.type,
            "is_weak": node.is_weak,
            "connected_entities_count": 0,
            "migrated_attributes": [],
            "connected_entity_ids": []
        }).execute()
        
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to insert relation")
        
        return response.data[0]
    except Exception as e:
        print(f"--- [LOG] CRITICAL ERROR in create_relation: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/relation-nodes/{relation_id}")
def update_relation(relation_id: str, node: Relation):
    # Only update name/x/y from frontend drag/rename
    # Metadata is updated via links
    response = supabase.table("relations").update({
        "name": node.name,
        "x": node.x,
        "y": node.y,
        "type": node.type,
        "is_weak": node.is_weak
    }).eq("id", relation_id).execute()
    
    if not response.data:
        raise HTTPException(status_code=404, detail="Relation not found")
    
    return response.data[0]


@app.delete("/relation-nodes")
def delete_all_relations_endpoint():
    supabase.table("relations").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    return {"message": "Deleted all relations."}


# ====================
# נתיבים - Relation Links
# ====================
@app.get("/relation-links")
def get_relation_links():
    response = supabase.table("relation_links").select("*").execute()
    return response.data


@app.post("/relation-links")
def create_relation_link(link: RelationLink):
    # 1. Create the link
    response = supabase.table("relation_links").insert({
        "relation_id": link.relation_id,
        "entity_id": link.entity_id,
        "link_type": link.link_type
    }).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to insert relation link")
    
    created_link = response.data[0]

    # 2. Update Relation Metadata
    try:
        recalculate_migrated_attributes(link.relation_id)
        sync_inheritance(link.relation_id)
    except Exception as e:
        print(f"--- [LOG] Error updating relation metadata: {e} ---")

    return created_link


@app.delete("/relation-links/{relation_id}/{entity_id}")
def delete_relation_link_specific(relation_id: str, entity_id: str):
    """
    Deletes a specific link between a relation and an entity.
    """
    print(f"--- [LOG] Deleting link between Relation {relation_id} and Entity {entity_id} ---")
    try:
        response = supabase.table("relation_links").delete().eq("relation_id", relation_id).eq("entity_id", entity_id).execute()
        
        # Recalculate metadata
        recalculate_migrated_attributes(relation_id)
        sync_inheritance(relation_id)
        
        return {"message": "Link deleted"}
    except Exception as e:
        print(f"--- [LOG] Error deleting relation link: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/relation-links/{link_id}")
def update_relation_link(link_id: str, link: RelationLink):
    """
    Updates a relation link (e.g. changing link_type from solid to dashed).
    """
    print(f"--- [LOG] Updating Link {link_id} to type {link.link_type} ---")
    try:
        response = supabase.table("relation_links").update({
            "link_type": link.link_type
        }).eq("id", link_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Link not found")
        
        print(f"--- [DEBUG] Link {link_id} updated to {link.link_type}. Triggering recalculation... ---")
        # Trigger updates
        recalculate_migrated_attributes(link.relation_id)
        sync_inheritance(link.relation_id)

        return response.data[0]
    except Exception as e:
        print(f"--- [LOG] Error updating relation link: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/relation-links")
def delete_all_relation_links():
    supabase.table("relation_links").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    return {"message": "Deleted all relation links."}
