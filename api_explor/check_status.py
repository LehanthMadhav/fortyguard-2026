import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FORTYGUARD_API_KEY")

if not API_KEY:
    raise ValueError("FORTYGUARD_API_KEY is missing from .env")

ACTIVITY_ID = "e9feb316-b56a-4ba9-885f-552a92b6fc22"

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

# Save complete API response
with open("heatmap_result.json", "w", encoding="utf-8") as file:
    json.dump(data, file, indent=2)

print("Complete response saved to heatmap_result.json")

# Print only useful summary information
activity_data = data.get("data", {})

print("\nActivity ID:", activity_data.get("activity_id"))
print("Status:", activity_data.get("status"))

result = activity_data.get("result", {})

map_data = result.get("map_data", {})
stats_data = result.get("stats_data", {})

print("\nMap Data:")
print("Type:", map_data.get("type"))
print("Number of features:", len(map_data.get("features", [])))

print("\nStatistics:")
print(json.dumps(stats_data, indent=2))