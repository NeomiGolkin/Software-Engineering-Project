from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client, Client
import os
from dotenv import load_dotenv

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
    x: float
    y: float


class Attribute(BaseModel):
    id: str | None = None
    entity_id: str
    name: str
    is_key: bool = False
    x: float
    y: float


class RelationNode(BaseModel):
    """
    המעויין עצמו - קשר ERD על הקנבס
    """
    id: str | None = None
    name: str
    x: float
    y: float


class RelationLink(BaseModel):
    """
    חיבור בין מעויין לישות אחת
    """
    id: str | None = None
    relation_id: str
    entity_id: str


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
    response = supabase.table("entities").insert({
        "name": entity.name,
        "x": entity.x,
        "y": entity.y
    }).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to insert entity")
    print(f"--- [LOG] Entity Created in DB: ID={response.data[0]['id']} ---")
    return response.data[0]


@app.put("/entities/{entity_id}")
def update_entity(entity_id: str, entity: Entity):
    response = supabase.table("entities").update({
        "name": entity.name,
        "x": entity.x,
        "y": entity.y
    }).eq("id", entity_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Entity not found")
    return response.data[0]


@app.delete("/entities")
def delete_all_entities():
    """
    מוחק את כל הישויות,
    את כל התכונות (Attributes),
    ואת כל קשרי ה-ERD (גם המעויינים וגם החיבורים).
    """
    print("--- [LOG] Deleting ALL entities, attributes and relations (ERD) ---")

    # ספירת ישויות / תכונות / קשרים לפני מחיקה (לוגים בלבד)
    entities_res = supabase.table("entities").select("id").execute()
    entities = entities_res.data or []

    attributes_res = supabase.table("attributes").select("id").execute()
    attributes = attributes_res.data or []

    relation_nodes_res = supabase.table("relation_nodes").select("id").execute()
    relation_nodes = relation_nodes_res.data or []

    relation_links_res = supabase.table("relation_links").select("id").execute()
    relation_links = relation_links_res.data or []

    # מחיקת כל ה-Entities
    for e in entities:
        supabase.table("entities").delete().eq("id", e["id"]).execute()

    # מחיקת כל ה-Attributes
    supabase.table("attributes").delete().execute()

    # מחיקת כל המעויינים + החיבורים
    supabase.table("relation_links").delete().execute()
    supabase.table("relation_nodes").delete().execute()

    # אם השארנו את הטבלה הישנה 'relations' - ננקה גם אותה (לא חובה)
    try:
        supabase.table("relations").delete().execute()
    except Exception:
        pass

    return {
        "message": (
            f"Deleted {len(entities)} entities, "
            f"{len(attributes)} attributes, "
            f"{len(relation_nodes)} relation nodes and "
            f"{len(relation_links)} relation links (plus old 'relations' if existed)."
        )
    }


# ====================
# Attributes
# ====================
@app.get("/attributes")
def get_attributes():
    response = supabase.table("attributes").select("*").execute()
    return response.data


@app.post("/attributes")
def create_attribute(attribute: Attribute):
    print(f"--- [LOG] Adding Attribute '{attribute.name}' to Entity ID: {attribute.entity_id} ---")
    response = supabase.table("attributes").insert({
        "entity_id": attribute.entity_id,
        "name": attribute.name,
        "is_key": attribute.is_key,
        "x": attribute.x,
        "y": attribute.y
    }).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to insert attribute")
    print(f"--- [LOG] Attribute Saved: ID={response.data[0]['id']} ---")
    return response.data[0]


@app.put("/attributes/{attribute_id}")
def update_attribute(attribute_id: str, attribute: Attribute):
    status = "PRIMARY KEY" if attribute.is_key else "Regular Attribute"
    print(f"--- [LOG] Updating Attribute '{attribute.name}': Status is now [{status}] ---")

    response = supabase.table("attributes").update({
        "name": attribute.name,
        "is_key": attribute.is_key,
        "x": attribute.x,
        "y": attribute.y
    }).eq("id", attribute_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Attribute not found")
    return response.data[0]


@app.delete("/attributes/{attribute_id}")
def delete_attribute(attribute_id: str):
    response = supabase.table("attributes").delete().eq("id", attribute_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Attribute not found")
    return {"message": "Attribute deleted"}


# ====================
# נתיבים - Relation Nodes (המעויינים)
# ====================
@app.get("/relation-nodes")
def get_relation_nodes():
    response = supabase.table("relation_nodes").select("*").execute()
    return response.data


@app.post("/relation-nodes")
def create_relation_node(node: RelationNode):
    response = supabase.table("relation_nodes").insert({
        "name": node.name,
        "x": node.x,
        "y": node.y,
    }).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to insert relation node")
    return response.data[0]


@app.put("/relation-nodes/{relation_id}")
def update_relation_node(relation_id: str, node: RelationNode):
    response = supabase.table("relation_nodes").update({
        "name": node.name,
        "x": node.x,
        "y": node.y,
    }).eq("id", relation_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Relation node not found")
    return response.data[0]


@app.delete("/relation-nodes")
def delete_all_relation_nodes():
    supabase.table("relation_nodes").delete().execute()
    return {"message": "Deleted all relation nodes."}


# ====================
# נתיבים - Relation Links (חיבור מעויין ↔ ישות)
# ====================
@app.get("/relation-links")
def get_relation_links():
    response = supabase.table("relation_links").select("*").execute()
    return response.data


@app.post("/relation-links")
def create_relation_link(link: RelationLink):
    response = supabase.table("relation_links").insert({
        "relation_id": link.relation_id,
        "entity_id": link.entity_id,
    }).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to insert relation link")
    return response.data[0]


@app.delete("/relation-links")
def delete_all_relation_links():
    supabase.table("relation_links").delete().execute()
    return {"message": "Deleted all relation links."}
