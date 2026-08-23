import os

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FORTYGUARD_API_KEY")

if not API_KEY:
    raise ValueError("FORTYGUARD_API_KEY is missing from .env")

url = "https://api.fortyguard.com/v1/heatmap"

headers = {
    "api-key": API_KEY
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
                        [-87.65, 41.85],
                        [-87.60, 41.85],
                        [-87.60, 41.90],
                        [-87.65, 41.90],
                        [-87.65, 41.85]
                    ]]
                }
            }
        ]
    },
    "date_time": {
        "start_date": "2024-07-15",
        "start_time": "14:00",
        "filter_type": 1
    },
    "granularity": 100
}

response = requests.post(url, headers=headers, json=payload, timeout=30)

print("Status code:", response.status_code)
print("Response:")
print(response.text)