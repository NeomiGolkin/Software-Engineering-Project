import requests
import json

url = "http://localhost:8000/diagrams"
payload = {
    "name": "TEST_NAME_123",
    "description": "DESC_EMPTY"
}

try:
    print(f"Sending payload: {payload}")
    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"Error: {e}")
