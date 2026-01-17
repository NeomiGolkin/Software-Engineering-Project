from passlib.context import CryptContext
import sys

print("Python version:", sys.version)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

try:
    pw = "testpassword123"
    print(f"Hashing password: '{pw}'")
    hashed = pwd_context.hash(pw)
    print(f"Success! Hash: {hashed}")
except Exception as e:
    print(f"Error during hashing: {e}")

try:
    import bcrypt
    print("Bcrypt version:", bcrypt.__version__)
except:
    print("Bcrypt not installed directly?")
