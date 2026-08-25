import json


def inspect_file(filename, hour):

    print("\n" + "=" * 60)
    print(f"INSPECTING {hour}:00 DATA")
    print("=" * 60)

    with open(filename, "r", encoding="utf-8") as file:
        data = json.load(file)

    activity_data = data.get("data", {})
    result = activity_data.get("result", {})
    map_data = result.get("map_data", {})

    features = map_data.get("features", [])

    print("Activity ID:", activity_data.get("activity_id"))
    print("Status:", activity_data.get("status"))
    print("Map type:", map_data.get("type"))
    print("Number of features:", len(features))

    if not features:
        print("No features found.")
        return

    print("\nFirst feature:")
    print(json.dumps(features[0], indent=2))

    print("\nFirst 5 feature properties:")
    
    for i, feature in enumerate(features[:5]):

        print("\nTile:", i)
        print("Properties:")
        print(json.dumps(
            feature.get("properties", {}),
            indent=2
        ))


inspect_file(
    "temperature_10.json",
    "10"
)

inspect_file(
    "temperature_11.json",
    "11"
)