import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FORTYGUARD_API_KEY")
ACTIVITIES_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "hourly_temperature_activities.json"
)

if not API_KEY:
    raise ValueError("FORTYGUARD_API_KEY is missing from .env")

URL = "https://api.fortyguard.com/v1/heatmap"

HEADERS = {
    "api-key": API_KEY,
    "Content-Type": "application/json"
}

# Same AOI used in our previous experiments
POLYGON_AOI = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [-74.0170, 40.7050],
                    [-74.0030, 40.7050],
                    [-74.0030, 40.7180],
                    [-74.0170, 40.7180],
                    [-74.0170, 40.7050]
                ]]
            }
        }
    ]
}


def submit_hour(hour):
    start_time = f"{hour:02d}:00"

    payload = {
        "polygon_aoi": POLYGON_AOI,

        "date_time": {
            "start_date": "2024-07-15",
            "start_time": start_time,
            "filter_type": 1
        },

        "granularity": 100,

        "analytic_type": "tcm"
    }

    response = requests.post(
        URL,
        headers=HEADERS,
        json=payload,
        timeout=60
    )

    print(f"\nHour: {start_time}")
    print("HTTP Status:", response.status_code)

    data = response.json()

    print("Message:", data.get("message"))

    if response.status_code != 200:
        print(json.dumps(data, indent=2))
        return None

    activity_id = data["data"]["activity_id"]


    print("Activity ID:", activity_id)

    return activity_id


# Submit only the remaining hours; existing activity IDs are preserved below.
hours = [12, 13, 14, 15, 16, 17]

try:
    with open(
        ACTIVITIES_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        results = json.load(file)
except FileNotFoundError:
    results = {}

for hour in hours:

    activity_id = submit_hour(hour)

    if activity_id:
        results[str(hour)] = activity_id


with open(
    ACTIVITIES_FILE,
    "w",
    encoding="utf-8"
) as file:
    json.dump(results, file, indent=2)


print("\n==============================")
print("SUBMISSION SUMMARY")
print("==============================")

for hour, activity_id in results.items():
    print(f"{hour}:00 → {activity_id}")

print(f"\nSaved to {ACTIVITIES_FILE}")