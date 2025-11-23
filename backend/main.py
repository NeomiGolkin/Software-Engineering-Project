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
    response = supabase.table("entities").insert({
        "name": entity.name,
        "x": entity.x,
        "y": entity.y
    }).execute()
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to insert entity")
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
    # בחרי את כל ה-ids
    entities = supabase.table("entities").select("id").execute().data
    if not entities:
        return {"message": "No entities to delete."}

    # מחק כל ישות לפי id חוקי
    for e in entities:
        supabase.table("entities").delete().eq("id", e["id"]).execute()

    return {"message": f"Deleted {len(entities)} entities."}