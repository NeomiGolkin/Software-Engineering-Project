from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client, Client
import os
from dotenv import load_dotenv

load_dotenv()  # טוען משתני סביבה

# ====================
# חיבור ל-Supabase
# ====================
SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
SUPABASE_KEY = os.getenv("VITE_SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

app = FastAPI()

# הרשה בקשות מה-frontend שלך
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # אפשר לשים כאן את הכתובת של האתר שלך
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====================
# מודלים
# ====================
class Entity(BaseModel):
    id: str | None = None
    name: str
    x: float
    y: float


# ====================
# נתיבים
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
    # print(f"Updating entity {entity_id}...") # Less interesting for the user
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
    print("--- [LOG] Deleting ALL entities and attributes ---")
    # בחרי את כל ה-ids
    entities = supabase.table("entities").select("id").execute().data
    if not entities:
        return {"message": "No entities to delete."}

    # מחק כל ישות לפי id חוקי
    for e in entities:
        supabase.table("entities").delete().eq("id", e["id"]).execute()

    return {"message": f"Deleted {len(entities)} entities."}


# ====================
# Attributes
# ====================
class Attribute(BaseModel):
    id: str | None = None
    entity_id: str
    name: str
    is_key: bool = False
    x: float
    y: float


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