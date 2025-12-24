import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")

if not url or not key:
    print("Error: SUPABASE_URL or SUPABASE_KEY not found in environment variables.")
    exit(1)

supabase: Client = create_client(url, key)

def fix_duplicates():
    print("--- Checking for duplicates in special_attributes ---")
    
    # Fetch all
    res = supabase.table("special_attributes").select("*").execute()
    rows = res.data or []
    
    seen = set()
    duplicates = []
    
    for row in rows:
        # Define uniqueness criteria: original_attribute_id + current_entity_id + relation_link_id
        # (A key from source, moved to target, via specific link)
        unique_key = (
            row["original_attribute_id"],
            row["current_entity_id"],
            row["relation_link_id"]
        )
        
        if unique_key in seen:
            duplicates.append(row["id"])
        else:
            seen.add(unique_key)
            
    print(f"Found {len(duplicates)} duplicates.")
    
    if duplicates:
        print("Deleting duplicates...")
        # Delete in batches if needed, but for now all at once
        supabase.table("special_attributes").delete().in_("id", duplicates).execute()
        print("Duplicates deleted.")
    else:
        print("No duplicates found.")

if __name__ == "__main__":
    fix_duplicates()
