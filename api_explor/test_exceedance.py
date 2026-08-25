import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FORTYGUARD_API_KEY")

if not API_KEY:
    raise ValueError("FORTYGUARD_API_KEY is missing from .env")

url = "https://api.fortyguard.com/v1/heatmap"

headers = {
    "api-key": API_KEY,
    "Content-Type": "application/json"
}

payload = {
    "polygon_aoi": {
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
    },

    "date_time": {
        "start_date": "2024-07-15",
        "start_time": "10:00",
        "end_time": "18:00",
        "filter_type": 2
    },

    "granularity": 100,

    "analytic_type": "exceedance",

    "threshold": 35,

    "direction": "above"
}

try:
    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=60
    )

    print("HTTP Status:", response.status_code)

    data = response.json()

    print(json.dumps(data, indent=2))

    # Save response
    with open("exceedance_submission.json", "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)

    if response.status_code == 200 and data.get("data"):
        activity_id = data["data"].get("activity_id")

        print("\nActivity ID:")
        print(activity_id)

        print("\nExceedance request submitted successfully.")

except requests.RequestException as e:
    print("Request failed:")
    print(e)