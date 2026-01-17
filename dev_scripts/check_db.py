from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()

url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("VITE_SUPABASE_KEY")

if not url or not key:
    print("Error: Missing credentials")
    exit(1)

supabase = create_client(url, key)

try:
    print("Checking diagram_metadata table...")
    res = supabase.table("diagram_metadata").select("*").execute()
    print(f"Rows found: {len(res.data)}")
    if len(res.data) > 0:
        row = res.data[0]
        print("Columns found:", row.keys())
        if "erd_result" in row:
            print(f"Row ID: {row.get('id')}")
            print(f"Column 'erd_result' EXISTS. Value: '{row['erd_result']}'")
            print(f"Column 'is_dirty' EXISTS. Value: {row.get('is_dirty')}")
        else:
            print("Column 'erd_result' MISSING.")
    else:
        print("Table is EMPTY.")
        
except Exception as e:
    print(f"Error: {e}")
