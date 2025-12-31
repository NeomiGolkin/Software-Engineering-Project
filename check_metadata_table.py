import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv("backend/.env")

url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("VITE_SUPABASE_KEY")

if not url or not key:
    print("Error: Missing env vars")
    exit(1)

supabase: Client = create_client(url, key)

print("Checking diagram_metadata table...")

try:
    # Try to select
    res = supabase.table("diagram_metadata").select("*").execute()
    print("Select success!")
    print(f"Rows found: {len(res.data)}")
    print(f"Data: {res.data}")
    
    # Try to insert/update if empty
    if not res.data:
        print("Table is empty. Attempting to insert default row...")
        res_insert = supabase.table("diagram_metadata").insert({
            "id": "00000000-0000-0000-0000-000000000000",
            "description": "Test description"
        }).execute()
        print("Insert success!")
        print(res_insert.data)
        
except Exception as e:
    print(f"Error accessing table: {e}")
    print("\nPOSSIBLE CAUSE: The table 'diagram_metadata' does not exist.")
    print("Please run the SQL migration script 'backend/add_diagram_metadata.sql' in your Supabase SQL Editor.")
