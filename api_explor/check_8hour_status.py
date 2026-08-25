import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FORTYGUARD_API_KEY")

if not API_KEY:
    raise ValueError("FORTYGUARD_API_KEY is missing from .env")

HEADERS = {
    "api-key": API_KEY
}

# Load the 8-hour Activity IDs
with open("hourly_temperature_activities.json", "r", encoding="utf-8") as file:
    activities = json.load(file)

all_results = {}

print("\n" + "=" * 60)
print("FORTYGUARD 8-HOUR EXPERIMENT STATUS CHECK")
print("=" * 60)

for hour, activity_id in activities.items():

    print(f"\nHour: {hour}:00")
    print(f"Activity ID: {activity_id}")

    url = f"https://api.fortyguard.com/v1/status/{activity_id}"

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=60
        )

        print(f"HTTP Status: {response.status_code}")

        data = response.json()

        all_results[hour] = data

        activity_data = data.get("data", {})

        status = activity_data.get("status")

        print(f"Activity Status: {status}")

        if status == "Completed":
            result = activity_data.get("result", {})

            map_data = result.get("map_data", {})
            features = map_data.get("features", [])

            print("Result: AVAILABLE")
            print(f"GeoJSON Features: {len(features)}")

        else:
            print("Result: NOT COMPLETED YET")

    except Exception as error:
        print(f"ERROR: {error}")

# Save complete responses
with open(
    "8hour_status_results.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(all_results, file, indent=2)

print("\n" + "=" * 60)
print("STATUS CHECK COMPLETED")
print("=" * 60)

print("\nSaved complete responses to:")
print("8hour_status_results.json")