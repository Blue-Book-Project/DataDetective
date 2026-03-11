import requests
import json

def test_upload():
    url = "http://localhost:8000/api/upload"
    file_path = "test_data.csv"
    
    with open(file_path, "rb") as f:
        files = {"file": (file_path, f, "text/csv")}
        response = requests.post(url, files=files)
        
    if response.status_code == 200:
        data = response.json()
        print("✅ Analysis Successful!")
        print(f"File: {data['filename']}")
        print(f"Session ID: {data['session_id']}")
        print("\n--- AI Summary ---")
        print(data['summary'])
    else:
        print(f"❌ Error {response.status_code}: {response.text}")

if __name__ == "__main__":
    test_upload()
