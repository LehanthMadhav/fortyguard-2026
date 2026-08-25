import os
import sys
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FORTYGUARD_API_KEY")

if not API_KEY:
    raise ValueError("FORTYGUARD_API_KEY is missing from .env")


def check_activity(activity_id, output_file):

    url = f"https://api.fortyguard.com/v1/status/{activity_id}"

    headers = {
        "api-key": API_KEY
    }

    print("\n========================================")
    print("Checking Activity")
    print("========================================")
    print("Activity ID:", activity_id)

    response = requests.get(
        url,
        headers=headers,
        timeout=60
    )

    print("HTTP Status:", response.status_code)

    data = response.json()

    # Save complete response
    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)

    print("Complete response saved to:", output_file)

    if response.status_code != 200:
        print("\nAPI Error:")
        print(json.dumps(data, indent=2))
        return False

    activity_data = data.get("data", {})

    print("\nActivity Status:")
    print(activity_data.get("status"))

    result = activity_data.get("result", {})

    map_data = result.get("map_data", {})
    stats_data = result.get("stats_data", {})

    features = map_data.get("features", [])

    print("\nMap Data:")
    print("Type:", map_data.get("type"))
    print("Number of features:", len(features))

    print("\nStatistics:")
    print(json.dumps(stats_data, indent=2))

    return True


# --------------------------------------------------
# Activity IDs from hourly_temperature_activities.json
# --------------------------------------------------

activities = {
    "10": "50d6cbd1-a779-408d-8394-a52c8a65a939",
    "11": "115c9e9b-4f33-424d-9297-c122dcf5a627"
}


print("\n========================================")
print("FORTYGUARD HOURLY TEMPERATURE CHECK")
print("========================================")

for hour, activity_id in activities.items():

    output_file = f"temperature_{hour}.json"

    check_activity(
        activity_id,
        output_file
    )


print("\n========================================")
print("HOURLY CHECK COMPLETED")
print("========================================")