from fastapi import APIRouter, HTTPException, Response, Depends, status
from pydantic import BaseModel, EmailStr
from supabase import Client
from typing import Optional
from datetime import datetime, timedelta, timezone
import os
import random
import jwt  # python-jose
import bcrypt
from dotenv import load_dotenv

load_dotenv()

# Setup Supabase
SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
# Prefer Service Role Key for backend (bypasses RLS), fallback to Anon Key
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("VITE_SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("Missing SUPABASE credentials (VITE_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY/VITE_SUPABASE_KEY)")

# We create a new client instance here or import from main if circular imports are managed.
# To avoid circular imports, we'll create a local client for this router or pass it via dependency injection.
# For simplicity, let's create it here (it's lightweight).
from supabase import create_client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

router = APIRouter(prefix="/auth", tags=["auth"])

# Security Config
SECRET_KEY = os.getenv("SECRET_KEY", "supersecretkey") # Should be in .env in prod
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7 # 7 days
TEMP_TOKEN_EXPIRE_MINUTES = 5

# pwd_context removed

# Models
class UserRegister(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Verify2FA(BaseModel):
    temp_token: str
    code: str

# Helpers
def get_password_hash(password):
    # Retrieve bytes, return string storage
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password, hashed_password):
    # Verify bytes against bytes
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# Endpoints

@router.post("/register")
def register(user: UserRegister):
    try:
        # 1. Check if user exists
        res = supabase.table("users").select("id").eq("email", user.email).execute()
        if res.data:
            raise HTTPException(status_code=400, detail="Email already registered")

        # 2. Hash password
        hashed_pw = get_password_hash(user.password)

        # 3. Create user
        data = {
            "email": user.email,
            "password_hash": hashed_pw
        }
        # Note: Depending on RLS, this might fail if Anon key doesn't have insert rights.
        # We assume the user has run the migration provided which opens inserts (or we need service role).
        final_res = supabase.table("users").insert(data).execute()
        return {"message": "User registered successfully", "user": final_res.data[0]}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Registration error: {e}")
        # Return the actual error to the client for debugging
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")

@router.post("/login")
def login(user: UserLogin):
    # 1. Find user
    res = supabase.table("users").select("*").eq("email", user.email).execute()
    if not res.data:
        raise HTTPException(status_code=400, detail="Invalid credentials")
    
    db_user = res.data[0]
    
    # 2. Verify password
    if not verify_password(user.password, db_user["password_hash"]):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    
    # 3. Generate 2FA Code (Mocked)
    # logic: generate 6 digit code, save to DB
    code = f"{random.randint(100000, 999999)}"
    expiry = datetime.now(timezone.utc) + timedelta(minutes=5)
    
    supabase.table("users").update({
        "pending_two_fa_code": code,
        "pending_two_fa_expiry": expiry.isoformat()
    }).eq("id", db_user["id"]).execute()
    
    # 4. Generate Temp Token
    temp_token = create_access_token(
        data={"sub": db_user["id"], "scope": "2fa_pending"},
        expires_delta=timedelta(minutes=TEMP_TOKEN_EXPIRE_MINUTES)
    )
    
    # In a real app, send email. Here, return in console/response (for dev).
    print(f"--- [AUTH] 2FA CODE FOR {user.email}: {code} ---")
    
    return {
        "message": "2FA code sent (check console)",
        "temp_token": temp_token,
        "dev_code_hint": code # Remove in prod!
    }

@router.post("/verify-2fa")
def verify_2fa(payload: Verify2FA, response: Response):
    # 1. Decode Temp Token
    try:
        payload_jwt = jwt.decode(payload.temp_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload_jwt.get("sub")
        scope = payload_jwt.get("scope")
        if scope != "2fa_pending":
            raise HTTPException(status_code=401, detail="Invalid token scope")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    # 2. Check DB for code
    res = supabase.table("users").select("*").eq("id", user_id).execute()
    if not res.data:
        print(f"--- [AUTH DEBUG] User {user_id} not found ---")
        raise HTTPException(status_code=404, detail="User not found")
    
    db_user = res.data[0]
    
    # Verify Code
    if db_user["pending_two_fa_code"] != payload.code:
        print(f"--- [AUTH DEBUG] Code Mismatch! DB: '{db_user['pending_two_fa_code']}' vs Received: '{payload.code}' ---")
        raise HTTPException(status_code=400, detail="Invalid 2FA code")
        
    # Verify Expiry
    # Parse ISO string to datetime
    expiry_str = db_user["pending_two_fa_expiry"]
    
    from dateutil import parser
    expiry_dt = parser.parse(expiry_str)
    
    now = datetime.now(timezone.utc)
    if now > expiry_dt:
         print(f"--- [AUTH DEBUG] Code Expired! Now: {now} > Expiry: {expiry_dt} ---")
         raise HTTPException(status_code=400, detail="Code expired")

    print(f"--- [AUTH DEBUG] Success! Code '{payload.code}' matched. ---")

    # 3. Clear Code (Consume it)
    supabase.table("users").update({
        "pending_two_fa_code": None,
        "pending_two_fa_expiry": None
    }).eq("id", user_id).execute()
    
    # 4. Issue Session Cookie
    access_token = create_access_token(
        data={"sub": user_id, "scope": "authenticated"},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    response.set_cookie(
        key="session_token",
        value=access_token,
        httponly=True,
        secure=False, # Set True in prod with HTTPS
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
    
    return {"message": "Login successful", "user": {"id": user_id, "email": db_user["email"]}}

@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("session_token")
    return {"message": "Logged out"}

@router.get("/me")
def get_current_user(session_token: Optional[str] = None):
    # Depending on how we read cookies in FastAPI
    # Usually we use Request object or Cookie param.
    # Let's use Cookie param (FastAPI resolves it automatically if name matches)
    pass
    # Re-declare function to use cookie dep
    
from fastapi import Cookie, Depends

# Reusable dependency: Returns user_id if authenticated, else None
async def get_optional_user_id(session_token: Optional[str] = Cookie(None)):
    if not session_token:
        # For optional auth endpoints (like guest view), we return None instead of error
        return None
        
    try:
        payload = jwt.decode(session_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        scope = payload.get("scope")
        if scope != "authenticated":
             return None
        return user_id
    except jwt.JWTError:
        return None


# The /me endpoint can use get_optional_user_id or implement strict checking
@router.get("/me")
async def me(user_id: Optional[str] = Depends(get_optional_user_id)):
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
        
    res = supabase.table("users").select("id, email, created_at").eq("id", user_id).execute()
    if not res.data:
        raise HTTPException(status_code=401, detail="User not found")
            
    return res.data[0]

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = None

@router.put("/me")
async def update_me(payload: UserUpdate, user_id: Optional[str] = Depends(get_optional_user_id)):
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    updates = {}
    if payload.email:
        # Check uniqueness
        res = supabase.table("users").select("id").eq("email", payload.email).neq("id", user_id).execute()
        if res.data:
            raise HTTPException(status_code=400, detail="Email already taken")
        updates["email"] = payload.email
        
    if payload.password:
        updates["password_hash"] = get_password_hash(payload.password)
        
    if not updates:
        return {"message": "No changes requested"}
        
    supabase.table("users").update(updates).eq("id", user_id).execute()
    
    # Fetch updated
    res = supabase.table("users").select("id, email, created_at").eq("id", user_id).execute()
    return res.data[0]

@router.delete("/me")
async def delete_me(response: Response, user_id: Optional[str] = Depends(get_optional_user_id)):
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
        
    # Cascade Delete: Diagrams -> Entities/Relations/Attributes/Links
    # 1. Get all user diagrams
    diagrams_res = supabase.table("diagram_metadata").select("id").eq("user_id", user_id).execute()
    diagram_ids = [d["id"] for d in (diagrams_res.data or [])]
    
    print(f"--- [AUTH] Deleting User {user_id} and {len(diagram_ids)} diagrams ---")
    
    # 2. Delete Contents for each diagram
    # Ideally should use SQL Cascade or a Supabase Edge Function, but doing it in code for now.
    # To optimize, we can use "in" queries if Supabase supports it well on delete for large sets.
    # Or loop loop (slow but safe).
    for d_id in diagram_ids:
        try:
             supabase.table("entities").delete().eq("diagram_id", d_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
             supabase.table("attributes").delete().eq("diagram_id", d_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
             supabase.table("relation_links").delete().eq("diagram_id", d_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
             supabase.table("relations").delete().eq("diagram_id", d_id).neq("id", "00000000-0000-0000-0000-000000000000").execute()
             # Also delete preview image? 
             # ...
        except Exception as e:
            print(f"Error deleting contents for diagram {d_id}: {e}")

    # 3. Delete Diagrams
    if diagram_ids:
        supabase.table("diagram_metadata").delete().in_("id", diagram_ids).execute()
        
    # 4. Delete User
    supabase.table("users").delete().eq("id", user_id).execute()
    
    # 5. Logout
    response.delete_cookie("session_token")
    
    return {"message": "Account deleted successfully"}

