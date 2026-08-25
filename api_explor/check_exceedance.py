import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FORTYGUARD_API_KEY")

if not API_KEY:
    raise ValueError("FORTYGUARD_API_KEY is missing from .env")

ACTIVITY_ID = "36797538-cdc1-4714-8383-8ef40fb28764"

url = f"https://api.fortyguard.com/v1/status/{ACTIVITY_ID}"

headers = {
    "api-key": API_KEY
}

response = requests.get(
    url,
    headers=headers,
    timeout=60
)

print("HTTP Status:", response.status_code)

data = response.json()

print("Status:", data.get("message"))

# Save the complete response
with open("exceedance_result.json", "w", encoding="utf-8") as file:
    json.dump(data, file, indent=2)

print("Complete response saved to exceedance_result.json")

activity_data = data.get("data", {})

print("\nActivity ID:", activity_data.get("activity_id"))
print("Activity Status:", activity_data.get("status"))

if activity_data.get("status") == "Completed":

    result = activity_data.get("result", {})

    map_data = result.get("map_data", {})
    stats_data = result.get("stats_data", {})

    print("\nExceedance Map")
    print("GeoJSON Type:", map_data.get("type"))
    print(
        "Number of Features:",
        len(map_data.get("features", []))
    )

    print("\nStatistics:")
    print(json.dumps(stats_data, indent=2))

elif activity_data.get("status") == "Processing":

    print("\nThe activity is still processing.")
    print("Run this script again after a few seconds.")

elif activity_data.get("status") == "Failed":

    print("\nThe FortyGuard activity failed.")
    print(json.dumps(data, indent=2))