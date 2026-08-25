import json

with open(
    "8hour_status_results.json",
    "r",
    encoding="utf-8"
) as file:
    data = json.load(file)

print("\n" + "=" * 60)
print("8-HOUR DATASET INSPECTION")
print("=" * 60)

total_hours = len(data)

print(f"\nNumber of hours: {total_hours}")

for hour, response in sorted(data.items(), key=lambda x: int(x[0])):

    activity_data = response.get("data", {})

    status = activity_data.get("status")

    result = activity_data.get("result", {})

    map_data = result.get("map_data", {})

    features = map_data.get("features", [])

    stats_data = result.get("stats_data", {})

    print("\n" + "-" * 50)
    print(f"Hour: {hour}:00")
    print(f"Status: {status}")
    print(f"GeoJSON Type: {map_data.get('type')}")
    print(f"Number of Features: {len(features)}")

    if features:
        properties = features[0].get("properties", {})

        print("First Tile Properties:")
        print(properties)

print("\n" + "=" * 60)
print("INSPECTION COMPLETE")
print("=" * 60)