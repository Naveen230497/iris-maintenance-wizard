import requests
import time
import random

API_URL = "http://localhost:8000/api/v1/ingest/reading"

print("📡 Connecting to IRIS Ingestion API...")
while True:
    # This represents a real sensor reading from your machine
    live_vibration = random.uniform(2.5, 3.5)
    
    payload = {
        "equipment_id": "HSM-FM-003",
        "sensor_name": "vibration_radial",
        "value": live_vibration,
        "unit": "mm/s"
    }
    
    # Push the real-time data to the server
    try:
        response = requests.post(API_URL, json=payload)
        result = response.json()
        status = "🚨 ANOMALY DETECTED" if result.get("anomaly") else "✅ Normal"
        print(f"Sent: {live_vibration:.2f} mm/s -> {status}")
    except Exception as e:
        print(f"Failed to connect to backend: {e}")
        
    time.sleep(1) # Send a reading every second
