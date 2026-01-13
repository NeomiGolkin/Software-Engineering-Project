from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from supabase import create_client, Client
import os
import base64
import logic # Import our new logic module
import sql_converter # Import new SQL converter
from dotenv import load_dotenv
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends
from routers import auth
from routers.auth import get_optional_user_id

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
# Create previews directory if it doesn't exist
# ====================
PREVIEWS_DIR = os.path.join(os.path.dirname(__file__), "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)

# ====================
# CORS - לאפשר חיבור מה-frontend
# ====================
app.add_middleware(
    CORSMiddleware,
    # When allow_credentials=True, we CANNOT use ["*"]. Must specify exact origins.
    allow_origins=[
        "http://localhost:5173", 
        "http://127.0.0.1:5173",
        "http://localhost:3000" # Just in case
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====================
# Link routers
# ====================
app.include_router(auth.router)

# ====================
# Static Files - Serve preview images
# ====================
app.mount("/api/previews", StaticFiles(directory=PREVIEWS_DIR), name="previews")

# ====================
# מודלים (Pydantic)
# ====================
class Entity(BaseModel):
    id: str | None = None
    name: str
    is_weak: bool = False
    x: float
    y: float
    diagram_id: str | None = None


class Attribute(BaseModel):
    id: str | None = None
    entity_id: str
    name: str
    is_key: bool = False
    origin_entity_id: str | None = None  # Track inheritance source
    x: float
    y: float
    diagram_id: str | None = None


class Relation(BaseModel):
    """
    המעויין עצמו - קשר ERD על הקנבס
    Strict Schema:
    id, name, x, y, type, is_weak, connected_entities_count, migrated_attributes, connected_entity_ids, identifying_count
    """
    id: str | None = None
    name: str
    x: float
    y: float
    type: str = "relation"  # 'relation' or 'inheritance'
    is_weak: bool = False
    identifying_count: int = 0  # Number of connected Circle Arrows (identifying relationships)
    connected_entities_count: int = 0
    migrated_attributes: List[List[Dict[str, Any]]] = [] # List of Lists (Configurations)
    connected_entity_ids: List[str] = [] # List of connected entity IDs
    diagram_id: str | None = None


class RelationLink(BaseModel):
    """
    חיבור בין מעויין לישות אחת
    """
    id: str | None = None
    relation_id: str
    entity_id: str
    link_type: str = "solid"  # 'solid', 'dashed', 'triangle', 'circle'
    role_name: str | None = None
    diagram_id: str | None = None


class DiagramMetadata(BaseModel):
    id: str | None = None
    name: str = "New Diagram"
    description: str = ""
    erd_result: str = ""
    sql_result: str = ""
    is_erd_dirty: bool = True
    is_sql_dirty: bool = True
    # New field for preview image
    preview_image: str | None = None
    # New validation field
    is_valid: bool = False


# ====================
# Helper: Mark Diagram as Dirty
# ====================
def mark_diagram_dirty(diagram_id: str | None = None):
    """
    Marks the diagram as dirty (structure changed), invalidating the cached ERD result.
    If diagram_id is None, it attempts to find one (legacy), but ideally it should be provided.
    """
    print(f"--- [LOG] Marking diagram {diagram_id} as dirty ---")
    try:
        if not diagram_id:
             # Fallback: update all or just log error?
             # For safety during migration, we might want to fetch default.
             # But let's assume valid ID is passed.
             # If None, we might hit the code path that scans all. 
             # Let's start with a fetch fallback to be safe for old calls.
             res = supabase.table("diagram_metadata").select("id").limit(1).execute()
             if res.data:
                diagram_id = res.data[0]["id"]
        
        if diagram_id:
            supabase.table("diagram_metadata").update({
                "is_erd_dirty": True,
                "is_sql_dirty": True
            }).eq("id", diagram_id).execute()
    except Exception as e:
        print(f"--- [LOG] Error marking diagram dirty: {e} ---")


# ====================
# Helper: Recalculate Migrated Attributes
# ====================
def recalculate_migrated_attributes(relation_id: str):
    """
    Recalculates 'migrated_attributes', 'connected_entities_count', 'connected_entity_ids', and 'identifying_count'.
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
                "connected_entity_ids": [],
                "identifying_count": 0
            }).eq("id", relation_id).execute()
            return

        # 2. Categorize links
        solid_links = [l for l in links if l.get("link_type") == "solid"]
        triangle_links = [l for l in links if l.get("link_type") == "triangle"]
        circle_links = [l for l in links if l.get("link_type") == "circle"]
        
        # Calculate Metadata
        connected_entity_ids = [l["entity_id"] for l in links]
        identifying_count = len(circle_links)  # Count of circle links
        
        print(f"--- [DEBUG] Found {len(triangle_links)} triangle, {len(circle_links)} circle, {len(solid_links)} solid links ---")

        configurations = []

        # Logic:
        # If ANY circle link exists -> It's a containment/1:1 relation (identifying).
        # migrated_attributes should be EMPTY (keys moved to special_attributes).
        if circle_links:
             print("--- [DEBUG] Circle link detected. Clearing migrated_attributes. ---")
             configurations = []
        else:
            # Normal Logic (Triangle/Solid)
            
            # Helper to build a configuration
            def build_config(key_link_ids: set):
                config = []
                # Optimization: Fetch all attributes for all connected entities in one go
                all_keys_res = supabase.table("attributes").select("*").in_("entity_id", connected_entity_ids).eq("is_key", True).execute()
                all_keys = all_keys_res.data or []
                
                # Also fetch Entity Names for mapping
                entities_res = supabase.table("entities").select("id, name").in_("id", connected_entity_ids).execute()
                entity_map = {e["id"]: e["name"] for e in entities_res.data}
                
                # Iterate over LINKS, not just Entity IDs (to handle recursion)
                for link in links:
                    ent_id = link["entity_id"]
                    entity_name = entity_map.get(ent_id)
                    if not entity_name:
                        continue
                    
                    # Filter keys for this entity
                    entity_keys = [k for k in all_keys if k["entity_id"] == ent_id]
                    
                    is_key_source = link["id"] in key_link_ids
                    
                    # Determine Attribute Name Prefix
                    # If role_name exists, use it. Otherwise use Entity Name.
                    prefix = link.get("role_name") or entity_name
                    
                    for k in entity_keys:
                        # Format: "Prefix.AttributeName"
                        final_attr_name = f"{prefix}.{k['name']}"
                        
                        config.append({
                            "attribute_name": final_attr_name,
                            "source_entity_name": entity_name,
                            "source_entity_id": ent_id,
                            "is_key": is_key_source,
                            "role_name": link.get("role_name") # Optional: store role name explicitly
                        })
                return config

            # Logic based on Link IDs now
            solid_link_ids = {l["id"] for l in solid_links}
            
            if not triangle_links:
                # No triangles -> All solids are keys
                config = build_config(solid_link_ids)
                configurations.append(config)
            else:
                # Triangles exist (m >= 1)
                # Rule: Key = All Solids + All Triangles EXCEPT ONE.
                # CHANGE: We only take the FIRST option to avoid "multiple options" in DB.
                
                if triangle_links:
                    t_excluded = triangle_links[0]
                    current_key_links = solid_link_ids.copy()
                    
                    # Add all OTHER triangles as keys
                    for t_other in triangle_links:
                        if t_other["id"] != t_excluded["id"]:
                            current_key_links.add(t_other["id"])
                            
                    configurations.append(build_config(current_key_links))
        
        # 5. Update the relation table
        print(f"--- [DEBUG] Updating relation {relation_id} with {len(configurations)} configurations. identifying_count={identifying_count} ---")
        # print(f"--- [DEBUG] Configs: {configurations} ---") # Uncomment for verbose logging
        supabase.table("relations").update({
            "migrated_attributes": configurations,
            "connected_entities_count": len(links),
            "connected_entity_ids": connected_entity_ids,
            "identifying_count": identifying_count
        }).eq("id", relation_id).execute()
        
        print(f"--- [LOG] Updated migrated_attributes for relation {relation_id} ---")
        
        # 6. Sync Circle Logic
        sync_circle_logic(relation_id)

    except Exception as e:
        print(f"--- [LOG] Error recalculating attributes for relation {relation_id}: {e} ---")
        import traceback
        traceback.print_exc()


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
                    "y": 0,
                    # We need diagram_id for attributes now. 
                    # Fetch it from child entity to be safe.
                    "diagram_id": child_inherited[0]["diagram_id"] if child_inherited else supabase.table("entities").select("diagram_id").eq("id", child_id).single().execute().data["diagram_id"]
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
# Helper: Sync Circle Logic (1:1 / Containment)
# ====================
def sync_circle_logic(relation_id: str):
    """
    Handles logic for Circle Arrows (1:1 / Containment).
    1. Identify if there is a 'circle' link.
    2. If YES:
       - Target Entity = Entity with 'circle' link.
       - Source Entity = Entity with 'solid'/'triangle' link (The one absorbing the attributes).
       - Action A: Copy Target's PKs to 'special_attributes' linked to Source.
       - Action B: Move Relation's attributes to Source (update entity_id).
       - Action C: Clear 'migrated_attributes' in Relation (it's absorbed).
    3. If NO (Cleanup):
       - Remove entries from 'special_attributes' for this relation.
       - Move Relation's attributes back to Relation.
    """
    print(f"--- [DEBUG] Syncing Circle Logic for Relation {relation_id} ---")
    try:
        # 1. Get all links
        links_res = supabase.table("relation_links").select("*").eq("relation_id", relation_id).execute()
        links = links_res.data or []
        # Sort links deterministically by ID to ensure stable Target/Source choices in symmetric cases
        links.sort(key=lambda x: x["id"])
        
        circle_links = [l for l in links if l.get("link_type") == "circle"]
        
        # --- GLOBAL CLEANUP ---
        # Always clean up special attributes for ALL links in this relation first.
        # This ensures no duplicates or stale data if a link changed type.
        link_ids = [l["id"] for l in links]
        if link_ids:
            supabase.table("special_attributes").delete().in_("relation_link_id", link_ids).execute()

        if not circle_links:
            # --- CLEANUP MODE (No circles left) ---
            print(f"--- [DEBUG] No circle links. Cleanup complete for relation {relation_id} ---")
            
            # Return Relation Attributes to Relation
            # Find attributes where origin_entity_id == relation_id
            # Set entity_id = relation_id, origin_entity_id = null
            print(f"--- [DEBUG] Returning attributes to relation {relation_id} ---")
            supabase.table("attributes").update({
                "entity_id": relation_id,
                "origin_entity_id": None
            }).eq("origin_entity_id", relation_id).execute()
            
            return

        # --- CIRCLE MODE ---
        # Identify Targets (Circle) and Sources (Solid/Triangle)
        # Targets = Entities giving up their keys (Absorbed)
        # Sources = Entities receiving keys (Absorbers)
        
        source_links = [l for l in links if l.get("link_type") != "circle"]
        
        if len(circle_links) >= 2 and not source_links:
            # --- SYMMETRIC CIRCLE MODE (N-WAY) ---
            # All N connected entities have circle arrows.
            # Requirement: Arbitrarily choose ONE entity to be the 'Target' (Provider).
            # All others become 'Source' (Absorber).
            
            print(f"--- [DEBUG] Symmetric Circle Detected ({len(circle_links)}-Way). Arbitrarily choosing one side as Provider, others as Absorbers. ---")
            
            # Treat circle_links[0] as our "Target" (Provider) - The one giving the key
            # Treat circle_links[1:] as our "Sources" (Absorbers) - The ones receiving the key
            
            fake_target_link = circle_links[0]
            new_sources = circle_links[1:]
            
            circle_links = [fake_target_link]
            source_links = new_sources
            
        elif not source_links:
            print("--- [LOG] Circle arrow requires at least one source entity (solid/triangle) ---")
            return
            
        # Action A: Migrate Targets' PKs to ALL Sources (special_attributes)
        # (Cleanup already done above)

        for target_link in circle_links:
            target_id = target_link["entity_id"]
            
            # 1. Get Target's Keys
            target_keys_res = supabase.table("attributes").select("*").eq("entity_id", target_id).eq("is_key", True).execute()
            target_keys = target_keys_res.data or []
            print(f"--- [DEBUG] Found {len(target_keys)} keys in Target {target_id} to migrate: {[k['name'] for k in target_keys]} ---")
            
            # 2. Insert into special_attributes for EACH Source
            for source_link in source_links:
                source_id = source_link["entity_id"]
                
                # WEAK ENTITY LOGIC:
                # If source_id is actually a RELATION (Weak Relation), we need to push the keys 
                # to the Entity connected to it (The Weak Entity).
                # Check if source_id exists in 'relations' table
                # We can optimize by checking if we have this data, or just query.
                # Let's query to be safe.
                
                final_destination_id = source_id
                
                # Check if source is a weak relation
                rel_check = supabase.table("relations").select("*").eq("id", source_id).eq("is_weak", True).execute()
                if rel_check.data:
                    # It IS a weak relation. Find the Weak Entity connected to it.
                    # The Weak Entity is connected via another link to this relation.
                    # We need to find links where relation_id = source_id (but wait, source_id IS the relation_id in that context?)
                    # No, in `source_link`, `entity_id` is the ID of the node on the other end.
                    # If the "Source" is a Relation, then `source_link` came from a RelationLink where `entity_id` pointed to a Relation?
                    # Wait, RelationLink connects Relation <-> Entity.
                    # If we have [Weak] --(Line)--> <WeakRel> --(Circle)--> [Strong]
                    # The Relation is <WeakRel>.
                    # The Links are:
                    # 1. Rel=<WeakRel>, Ent=[Weak], Type=Solid
                    # 2. Rel=<WeakRel>, Ent=[Strong], Type=Circle
                    #
                    # In `sync_circle_logic`, we are processing Relation <WeakRel>.
                    # `circle_links` contains Link #2 (Ent=[Strong]). Target=[Strong].
                    # `source_links` contains Link #1 (Ent=[Weak]). Source=[Weak].
                    #
                    # So `source_id` IS ALREADY the Weak Entity!
                    # Because `source_links` are links connected to THIS relation.
                    # And `source_link["entity_id"]` is the entity connected.
                    # So if the structure is standard, `source_id` is the Weak Entity.
                    #
                    # CONCLUSION: No change needed for standard Weak Entity structure!
                    # The keys from Strong (Target) will be moved to Weak (Source) automatically.
                    pass
                
                print(f"--- [DEBUG] Migrating keys from Target {target_id} to Source {final_destination_id} ---")
                
                for key in target_keys:
                    # Determine prefix for special attribute name
                    # If target_link has role_name, use it. Else use Target Entity Name.
                    # We need Target Entity Name.
                    target_entity_name = "Unknown"
                    # Fetch if not available (optimization: could fetch earlier)
                    t_ent_res = supabase.table("entities").select("name").eq("id", target_id).execute()
                    if t_ent_res.data:
                        target_entity_name = t_ent_res.data[0]["name"]

                    prefix = target_link.get("role_name") or target_entity_name
                    final_attr_name = f"{prefix}.{key['name']}"

                    # Use upsert to avoid crashing if the constraint is violated due to race conditions
                    supabase.table("special_attributes").upsert({
                        "original_attribute_id": key["id"],
                        "original_attribute_name": final_attr_name, # Use prefixed name
                        "source_entity_id": target_id,   # The one providing the key (B)
                        "current_entity_id": final_destination_id,  # The one absorbing it (A)
                        "relation_link_id": target_link["id"],
                        # Need diagram_id. Fetch from key attribute or relation link
                        "diagram_id": target_link["diagram_id"]
                    }, on_conflict="original_attribute_id, current_entity_id, relation_link_id").execute()
            
        # Action B: Move Relation's Attributes to Source(s)
        # Decision: Move to the FIRST source found. 
        # Moving to multiple sources is impossible for a single attribute row (1:1 mapping).
        # Unless we duplicate, which is complex. Assuming 1st source is sufficient for now.
        primary_source_id = source_links[0]["entity_id"]
        
        # Debug: See what we are moving
        rel_attrs_res = supabase.table("attributes").select("*").eq("entity_id", relation_id).execute()
        rel_attrs = rel_attrs_res.data or []
        print(f"--- [DEBUG] Found {len(rel_attrs)} attributes on Relation {relation_id} to move to Primary Source {primary_source_id}: {[a['name'] for a in rel_attrs]} ---")
        
        # 1. Move from Relation to Primary Source
        supabase.table("attributes").update({
            "entity_id": primary_source_id,
            "origin_entity_id": relation_id # Mark origin so we can return them
        }).eq("entity_id", relation_id).execute()
        
        # 2. If they were already on another source (e.g. switched direction), move them to new Primary Source
        supabase.table("attributes").update({
            "entity_id": primary_source_id
        }).eq("origin_entity_id", relation_id).execute()
        
        # Action C: Clear migrated_attributes in Relation (Visual cleanup)
        supabase.table("relations").update({
            "migrated_attributes": []
        }).eq("id", relation_id).execute()

    except Exception as e:
        print(f"--- [LOG] Error in sync_circle_logic: {e} ---")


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
class DiagramCreate(BaseModel):
    description: str = "New Diagram"
    name: str = "New Diagram"  # New field

@app.get("/diagrams")
def get_diagrams(user_id: Optional[str] = Depends(get_optional_user_id)):
    query = supabase.table("diagram_metadata").select("*").order("updated_at", desc=True)
    
    if user_id:
        # Show User's diagrams
        # Note: In a real "Sharing" feature, we might also show shared ones.
        query = query.eq("user_id", user_id)
    else:
        # Guest Mode: Show diagrams with user_id is NULL (Public/Guest)
        query = query.is_("user_id", "null")
        
    response = query.execute()
    return response.data


class PreviewUpload(BaseModel):
    image_data: str  # base64 encoded PNG


@app.post("/diagrams/{diagram_id}/preview")
def upload_preview(diagram_id: str, preview: PreviewUpload):
    """
    Receives a base64-encoded PNG image and saves it as a preview thumbnail.
    Updates the diagram_metadata table with the filename.
    """
    try:
        # Remove data URL prefix if present (e.g., "data:image/png;base64,")
        image_data = preview.image_data
        if ";base64," in image_data:
            image_data = image_data.split(";base64,")[1]
        
        # Decode base64 to bytes
        image_bytes = base64.b64decode(image_data)
        
        # Save to file
        filename = f"{diagram_id}.png"
        filepath = os.path.join(PREVIEWS_DIR, filename)
        
        with open(filepath, "wb") as f:
            f.write(image_bytes)
        
        # Update database
        supabase.table("diagram_metadata").update({
            "preview_image": filename
        }).eq("id", diagram_id).execute()
        
        return {"success": True, "filename": filename}
        
    except Exception as e:
        print(f"--- [LOG] Error uploading preview for {diagram_id}: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/diagrams")
def create_diagram(diagram: DiagramCreate, user_id: Optional[str] = Depends(get_optional_user_id)):
    response = supabase.table("diagram_metadata").insert({
        "name": diagram.name,
        "description": diagram.description,
        "is_erd_dirty": True,
        "is_sql_dirty": True,
        "user_id": user_id # Associate with creator (or NULL if guest)
    }).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to create diagram")
    return response.data[0]

@app.get("/entities")
def get_entities(diagram_id: str):
    response = supabase.table("entities").select("*").eq("diagram_id", diagram_id).execute()
    return response.data


# ====================
# Helper: Verify Diagram Ownership
# ====================
def verify_diagram_ownership(diagram_id: str, user_id: str | None):
    """
    Verifies that the current user owns the diagram.
    - If diagram is Public (user_id is NULL), allow access.
    - If diagram has user_id, it must match current user_id.
    """
    if not diagram_id:
        return 
        
    try:
        res = supabase.table("diagram_metadata").select("user_id").eq("id", diagram_id).single().execute()
        if not res.data:
            return 
            
        owner_id = res.data["user_id"]
        
        # 1. Public Diagram (Guest Mode)
        if owner_id is None:
            return

        # 2. Private Diagram
        if owner_id != user_id:
            print(f"--- [AUTH] Access Denied: User {user_id} tried to access {diagram_id} owned by {owner_id} ---")
            raise HTTPException(status_code=403, detail="You do not have permission to modify this diagram")
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"--- [LOG] Error verifying ownership: {e} ---")
        raise HTTPException(status_code=500, detail="Authorization check failed")


@app.delete("/diagrams/{diagram_id}")
def delete_diagram(diagram_id: str, user_id: Optional[str] = Depends(get_optional_user_id)):
    # 1. Verify Ownership
    verify_diagram_ownership(diagram_id, user_id)
    # 1. Delete all contents (Entities, Attributes, Relations, Links)
    # Reusing the logic from delete_all_entities but calling explicitly
    print(f"--- [LOG] Deleting Diagram {diagram_id} ---")
    try:
        supabase.table("entities").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
        supabase.table("attributes").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
        supabase.table("relation_links").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
        supabase.table("relations").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception as e:
        print(f"--- [LOG] Error cleaning up diagram contents: {e} ---")

    # 2. Delete Preview Image File
    try:
        preview_path = os.path.join(PREVIEWS_DIR, f"{diagram_id}.png")
        if os.path.exists(preview_path):
            os.remove(preview_path)
            print(f"--- [LOG] Deleted preview image for {diagram_id} ---")
    except Exception as e:
        print(f"--- [LOG] Error deleting preview image: {e} ---")

    # 3. Delete Metadata
    try:
        response = supabase.table("diagram_metadata").delete().eq("id", diagram_id).execute()
        return {"message": "Diagram deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/entities")
def create_entity(entity: Entity, user_id: Optional[str] = Depends(get_optional_user_id)):
    verify_diagram_ownership(entity.diagram_id, user_id)
    print(f"--- [LOG] Creating Entity: {entity.name} at ({entity.x}, {entity.y}) ---")
    try:
        response = supabase.table("entities").insert({
            "name": entity.name,
            "is_weak": entity.is_weak,
            "x": entity.x,
            "y": entity.y,
            "diagram_id": entity.diagram_id
        }).execute()
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to insert entity")
        
        # New entity has no attributes, so no inheritance sync needed yet.
        mark_diagram_dirty(entity.diagram_id)
        return response.data[0]
    except Exception as e:
        print(f"--- [LOG] CRITICAL ERROR in create_entity: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/entities/{entity_id}")
def update_entity(entity_id: str, entity: Entity, user_id: Optional[str] = Depends(get_optional_user_id)):
    # Fetch current state to check for logical changes
    # Use limit(1) instead of single() for robustness
    current_res = supabase.table("entities").select("*").eq("id", entity_id).limit(1).execute()
    current_data = current_res.data[0] if current_res.data else None
    
    # Verify ownership using diagram_id from stored entity (or fallback to payload if missing)
    if current_data:
        verify_diagram_ownership(current_data["diagram_id"], user_id)
    elif entity.diagram_id:
        verify_diagram_ownership(entity.diagram_id, user_id)

    response = supabase.table("entities").update({
        "name": entity.name,
        "is_weak": entity.is_weak,
        "x": entity.x,
        "y": entity.y
    }).eq("id", entity_id).execute()
    
    if not response.data:
        raise HTTPException(status_code=404, detail="Entity not found")
    
    # Check for logical changes
    if current_data:
        # Handle potential None values in DB by defaulting
        curr_name = current_data.get("name") or ""
        new_name = entity.name or ""
        curr_weak = current_data.get("is_weak") or False
        new_weak = entity.is_weak or False

        if curr_name != new_name or curr_weak != new_weak:
            print(f"--- [LOG] Logical change for Entity {entity_id}: Name '{curr_name}'->'{new_name}', Weak {curr_weak}->{new_weak} ---")
            # FIX: Use diagram_id from DB record if available
            d_id = current_data.get("diagram_id") or entity.diagram_id
            mark_diagram_dirty(d_id)
        else:
            # Logical fields are the same. Check if visual fields changed (just for logging)
            curr_x = current_data.get("x")
            curr_y = current_data.get("y")
            if curr_x != entity.x or curr_y != entity.y:
                print(f"--- [LOG] Visual change only for Entity {entity_id} (Moved). NOT marking dirty. ---")
            else:
                print(f"--- [LOG] No change detected for Entity {entity_id}. ---")
    else:
        # Fallback if fetch failed
        print("--- [WARN] Could not fetch current entity data. Marking dirty to be safe. ---")
        mark_diagram_dirty(entity.diagram_id)
        
    return response.data[0]


@app.delete("/entities")
def delete_all_entities(diagram_id: str, user_id: Optional[str] = Depends(get_optional_user_id)):
    verify_diagram_ownership(diagram_id, user_id)
    print(f"--- [LOG] Deleting ALL entities, attributes and relations for diagram {diagram_id} ---")
    try:
        supabase.table("entities").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass
    try:
        supabase.table("attributes").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass
    try:
        supabase.table("relation_links").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass
    try:
        supabase.table("relations").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
    except Exception: pass
    
    # Cleanup old tables if they exist (legacy, maybe skip for diagram specific? or assume they don't have diagram_id)
    # If they don't have diagram_id, they are global or default. 
    # Let's skip cleaning default table/legacy table here to avoid error or wiping unintentional data.
    # OR we assume relation_nodes acts as relations legacy.
    # try:
    #     supabase.table("relation_nodes").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    # except Exception: pass

    mark_diagram_dirty(diagram_id)
    return {"message": "Deleted all data for diagram."}


# ====================
# Attributes
# ====================
@app.get("/attributes")
def get_attributes(diagram_id: str):
    response = supabase.table("attributes").select("*").eq("diagram_id", diagram_id).execute()
    return response.data


@app.post("/attributes")
def create_attribute(attribute: Attribute, user_id: Optional[str] = Depends(get_optional_user_id)):
    verify_diagram_ownership(attribute.diagram_id, user_id)
    response = supabase.table("attributes").insert({
        "entity_id": attribute.entity_id,
        "name": attribute.name,
        "is_key": attribute.is_key,
        "x": attribute.x,
        "y": attribute.y,
        "x": attribute.x,
        "y": attribute.y,
        "origin_entity_id": attribute.origin_entity_id,
        "diagram_id": attribute.diagram_id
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
    
    mark_diagram_dirty(attribute.diagram_id)
    return created_attr


@app.put("/attributes/{attribute_id}")
def update_attribute(attribute_id: str, attribute: Attribute, user_id: Optional[str] = Depends(get_optional_user_id)):
    # Fetch current state
    current_res = supabase.table("attributes").select("*").eq("id", attribute_id).limit(1).execute()
    current_data = current_res.data[0] if current_res.data else None
    
    if not current_data:
        raise HTTPException(status_code=404, detail="Attribute not found")

    d_id = current_data.get("diagram_id") or attribute.diagram_id
    verify_diagram_ownership(d_id, user_id)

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

    # Check for logical changes
    if current_data:
        curr_name = current_data.get("name") or ""
        new_name = attribute.name or ""
        curr_key = current_data.get("is_key") or False
        new_key = attribute.is_key or False
        curr_origin = current_data.get("origin_entity_id")
        new_origin = attribute.origin_entity_id

        if (curr_name != new_name or 
            curr_key != new_key or 
            curr_origin != new_origin):
            print(f"--- [LOG] Logical change for Attribute {attribute_id} ---")
            # FIX: Use diagram_id from DB
            d_id = current_data.get("diagram_id") or attribute.diagram_id
            mark_diagram_dirty(d_id)
        else:
            curr_x = current_data.get("x")
            curr_y = current_data.get("y")
            if curr_x != attribute.x or curr_y != attribute.y:
                print(f"--- [LOG] Visual change only for Attribute {attribute_id} (Moved). NOT marking dirty. ---")
            else:
                print(f"--- [LOG] No change detected for Attribute {attribute_id}. ---")
    else:
        print("--- [WARN] Could not fetch current attribute data. Marking dirty to be safe. ---")
        mark_diagram_dirty(attribute.diagram_id)

    return response.data[0]


@app.delete("/attributes/{attribute_id}")
def delete_attribute(attribute_id: str, user_id: Optional[str] = Depends(get_optional_user_id)):
    # FIX: Fetch diagram_id too
    attr_res = supabase.table("attributes").select("entity_id", "is_key", "diagram_id").eq("id", attribute_id).execute()
    entity_id = None
    was_key = False
    diagram_id = None
    if attr_res.data:
        entity_id = attr_res.data[0]["entity_id"]
        was_key = attr_res.data[0]["is_key"]
        diagram_id = attr_res.data[0]["diagram_id"]
    
    if not diagram_id:
        return {"message": "Attribute not found or has no diagram_id"}

    verify_diagram_ownership(diagram_id, user_id)
    # FIX: Fetch diagram_id too
    attr_res = supabase.table("attributes").select("entity_id", "is_key", "diagram_id").eq("id", attribute_id).execute()
    entity_id = None
    was_key = False
    diagram_id = None
    if attr_res.data:
        entity_id = attr_res.data[0]["entity_id"]
        was_key = attr_res.data[0]["is_key"]
        diagram_id = attr_res.data[0]["diagram_id"]

    response = supabase.table("attributes").delete().eq("id", attribute_id).execute()
    
    if entity_id and was_key:
        update_connected_relations_for_entity(entity_id)

    mark_diagram_dirty(diagram_id)
    return {"message": "Attribute deleted"}


# ====================
# נתיבים - Relation (הטבלה החדשה)
# ====================
# Note: Frontend might still be calling /relation-nodes. We can keep the endpoint name 
# but interact with 'relation' table.
@app.get("/relation-nodes")
def get_relations(diagram_id: str):
    response = supabase.table("relations").select("*").eq("diagram_id", diagram_id).execute()
    return response.data


@app.post("/relation-nodes")
def create_relation(node: Relation, user_id: Optional[str] = Depends(get_optional_user_id)):
    verify_diagram_ownership(node.diagram_id, user_id)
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
            "connected_entity_ids": [],
            "diagram_id": node.diagram_id
        }).execute()
        
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to insert relation")
        
        mark_diagram_dirty(node.diagram_id)
        return response.data[0]
    except Exception as e:
        print(f"--- [LOG] CRITICAL ERROR in create_relation: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/relation-nodes/{relation_id}")
def update_relation(relation_id: str, node: Relation, user_id: Optional[str] = Depends(get_optional_user_id)):
    # Fetch current state
    current_res = supabase.table("relations").select("*").eq("id", relation_id).limit(1).execute()
    current_data = current_res.data[0] if current_res.data else None
    
    if not current_data:
        raise HTTPException(status_code=404, detail="Relation not found")

    d_id = current_data.get("diagram_id") or node.diagram_id
    verify_diagram_ownership(d_id, user_id)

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
    
    # Check for logical changes
    if current_data:
        curr_name = current_data.get("name") or ""
        new_name = node.name or ""
        curr_type = current_data.get("type") or "relation"
        new_type = node.type or "relation"
        curr_weak = current_data.get("is_weak") or False
        new_weak = node.is_weak or False

        if (curr_name != new_name or 
            curr_type != new_type or 
            curr_weak != new_weak):
            print(f"--- [LOG] Logical change for Relation {relation_id} ---")
            # FIX: Use diagram_id from DB
            d_id = current_data.get("diagram_id") or node.diagram_id
            mark_diagram_dirty(d_id)
        else:
            curr_x = current_data.get("x")
            curr_y = current_data.get("y")
            if curr_x != node.x or curr_y != node.y:
                print(f"--- [LOG] Visual change only for Relation {relation_id} (Moved). NOT marking dirty. ---")
            else:
                print(f"--- [LOG] No change detected for Relation {relation_id}. ---")
    else:
        print("--- [WARN] Could not fetch current relation data. Marking dirty to be safe. ---")
        mark_diagram_dirty(node.diagram_id)
        
    return response.data[0]


@app.delete("/relation-nodes")
def delete_all_relations_endpoint(diagram_id: str, user_id: Optional[str] = Depends(get_optional_user_id)):
    verify_diagram_ownership(diagram_id, user_id)
    supabase.table("relations").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
    mark_diagram_dirty(diagram_id)
    return {"message": "Deleted all relations."}


# ====================
# נתיבים - Relation Links
# ====================
@app.get("/relation-links")
def get_relation_links(diagram_id: str):
    response = supabase.table("relation_links").select("*").eq("diagram_id", diagram_id).execute()
    return response.data


@app.delete("/relation-links")
def delete_all_relation_links(diagram_id: str, user_id: Optional[str] = Depends(get_optional_user_id)):
    verify_diagram_ownership(diagram_id, user_id)
    supabase.table("relation_links").delete().eq("diagram_id", diagram_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
    mark_diagram_dirty(diagram_id)
    return {"message": "Deleted all relation links."}


# ====================
# Diagram Metadata
# ====================
@app.get("/diagram-metadata")
def get_diagram_metadata(diagram_id: str):
    # Fetch specific diagram
    response = supabase.table("diagram_metadata").select("*").eq("id", diagram_id).limit(1).execute()
    if response.data:
        return response.data[0]
    # If no metadata exists, return default
    return {"id": None, "description": ""}

@app.get("/")
def root():
    return {"message": "Backend is running. Go to http://localhost:5173 to use the app."}

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.put("/diagram-metadata")
def update_diagram_metadata(metadata: DiagramMetadata, user_id: Optional[str] = Depends(get_optional_user_id)):
    print(f"--- [LOG] Updating Metadata for {metadata.id} ---")
    if metadata.id:
        # Verify ownership
        verify_diagram_ownership(metadata.id, user_id)
        
        # Check current state
        res = supabase.table("diagram_metadata").select("*").eq("id", metadata.id).limit(1).execute()
        if res.data:
             response = supabase.table("diagram_metadata").update({
                "name": metadata.name,
                "description": metadata.description,
                "is_valid": metadata.is_valid
             }).eq("id", metadata.id).execute()
             return response.data[0]
        
        # Fallback to old behavior if no ID
        pass
    else:
        # Create new
        response = supabase.table("diagram_metadata").insert({
            "name": metadata.name,
            "description": metadata.description,
            "user_id": user_id
        }).execute()
        return response.data[0]
        
    return {"error": "Invalid operation"}
        



@app.post("/relation-links")
def create_relation_link(link: RelationLink, user_id: Optional[str] = Depends(get_optional_user_id)):
    verify_diagram_ownership(link.diagram_id, user_id)
    # 1. Create the link
    response = supabase.table("relation_links").insert({
        "relation_id": link.relation_id,
        "entity_id": link.entity_id,
        "link_type": link.link_type,
        "role_name": link.role_name,
        "diagram_id": link.diagram_id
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

    # FIX: Ensure diagram_id is present
    d_id = link.diagram_id
    if not d_id:
        # Fetch from relation if unknown
        rel_data = supabase.table("relations").select("diagram_id").eq("id", link.relation_id).single().execute()
        if rel_data.data:
            d_id = rel_data.data["diagram_id"]
            
    mark_diagram_dirty(d_id)
    return created_link


@app.delete("/relation-links/{relation_id}/{entity_id}")
def delete_relation_link_specific(relation_id: str, entity_id: str, user_id: Optional[str] = Depends(get_optional_user_id)):
    """
    Deletes a specific link between a relation and an entity.
    """
    print(f"--- [LOG] Deleting link between Relation {relation_id} and Entity {entity_id} ---")
    try:
        # FIX: Fetch diagram_id BEFORE deleting or from Relation
        rel_res = supabase.table("relations").select("diagram_id").eq("id", relation_id).single().execute()
        d_id = rel_res.data["diagram_id"] if rel_res.data else None
        
        response = supabase.table("relation_links").delete().eq("relation_id", relation_id).eq("entity_id", entity_id).execute()
        
        # Recalculate metadata
        recalculate_migrated_attributes(relation_id)
        sync_inheritance(relation_id)
        
        mark_diagram_dirty(d_id)
        return {"message": "Link deleted"}
    except Exception as e:
        print(f"--- [LOG] Error deleting relation link: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/relation-links/{link_id}")
def update_relation_link(link_id: str, link: RelationLink, user_id: Optional[str] = Depends(get_optional_user_id)):
    """
    Updates a relation link (e.g. changing link_type from solid to dashed).
    """
    print(f"--- [LOG] Updating Link {link_id} to type {link.link_type} ---")
    try:
        response = supabase.table("relation_links").update({
            "link_type": link.link_type,
            "role_name": link.role_name
        }).eq("id", link_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Link not found")
        
        print(f"--- [DEBUG] Link {link_id} updated to {link.link_type}. Triggering recalculation... ---")
        # Trigger updates
        recalculate_migrated_attributes(link.relation_id)
        sync_inheritance(link.relation_id)

        mark_diagram_dirty()
        return response.data[0]
    except Exception as e:
        print(f"--- [LOG] Error updating relation link: {e} ---")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/relation-links")
def delete_all_relation_links_legacy():
    raise HTTPException(status_code=403, detail="Global delete not allowed")

@app.get("/convert/erd")
def convert_to_erd(diagram_id: str):
    # 1. Check if dirty
    try:
        res = supabase.table("diagram_metadata").select("id, erd_result, is_erd_dirty").eq("id", diagram_id).single().execute()
        if res.data:
            metadata = res.data
            if not metadata.get("is_erd_dirty") and metadata.get("erd_result"):
                print("--- [LOG] Returning cached ERD result ---")
                return {"text": metadata["erd_result"]}
    except Exception as e:
        print(f"--- [LOG] Error checking cache: {e} ---")

    # 2. Calculate new result
    print("--- [LOG] Calculating new ERD result... ---")
    text = logic.generate_erd_description(diagram_id)
    print(f"--- [DEBUG] Generated ERD Text: {text} ---")
    
    # 3. Save to DB and clear dirty flag
    try:
        response = supabase.table("diagram_metadata").update({
            "erd_result": text,
            "is_erd_dirty": False
        }).eq("id", diagram_id).execute()
        print(f"--- [DEBUG] Update Response: {response.data} ---")
    except Exception as e:
        print(f"--- [LOG] Error saving ERD result: {e} ---")

    return {"text": text}


@app.post("/convert/reset-erd")
def reset_erd_conversion(payload: dict):
    """
    Clears the saved ERD result.
    Expects payload: {"diagram_id": "..."}
    """
    diagram_id = payload.get("diagram_id")
    if not diagram_id:
        raise HTTPException(status_code=400, detail="Missing diagram_id")

    try:
        supabase.table("diagram_metadata").update({
            "erd_result": "",
            "is_erd_dirty": True 
        }).eq("id", diagram_id).execute()
        return {"message": "ERD result cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/convert/reset-sql")
def reset_sql_conversion(payload: dict):
    """
    Clears the saved SQL result.
    Expects payload: {"diagram_id": "..."}
    """
    diagram_id = payload.get("diagram_id")
    if not diagram_id:
        raise HTTPException(status_code=400, detail="Missing diagram_id")

    try:
        supabase.table("diagram_metadata").update({
            "sql_result": "",
            "is_sql_dirty": True 
        }).eq("id", diagram_id).execute()
        return {"message": "SQL result cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/convert/sql")
def convert_to_sql(diagram_id: str):
    # 1. Check if dirty
    try:
        res = supabase.table("diagram_metadata").select("id, sql_result, is_sql_dirty").eq("id", diagram_id).single().execute()
        if res.data:
            metadata = res.data
            if not metadata.get("is_sql_dirty") and metadata.get("sql_result"):
                print("--- [LOG] Returning cached SQL result ---")
                return {"text": metadata["sql_result"]}
    except Exception as e:
        print(f"--- [LOG] Error checking SQL cache: {e} ---")

    text = sql_converter.generate_sql_ddl(diagram_id)
    
    # Update is_sql_dirty flag to False and save result
    try:
        supabase.table("diagram_metadata").update({
            "sql_result": text,
            "is_sql_dirty": False
        }).eq("id", diagram_id).execute()
    except Exception as e:
        print(f"--- [LOG] Error updating dirty flag for SQL: {e} ---")

    return {"text": text}
