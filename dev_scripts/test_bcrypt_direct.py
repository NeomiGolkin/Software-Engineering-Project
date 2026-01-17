import bcrypt

try:
    password = b"testpassword123"
    print(f"Hashing: {password}")
    hashed = bcrypt.hashpw(password, bcrypt.gensalt())
    print(f"Hash success: {hashed}")
    
    if bcrypt.checkpw(password, hashed):
        print("Verify success")
    else:
        print("Verify failed")
        
except Exception as e:
    print(f"Error: {e}")
