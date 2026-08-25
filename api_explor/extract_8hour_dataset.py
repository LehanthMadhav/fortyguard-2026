import json
import csv

INPUT_FILE = "8hour_status_results.json"
OUTPUT_CSV = "8hour_temperature_dataset.csv"
OUTPUT_JSON = "8hour_temperature_dataset.json"

# --------------------------------------------------
# Load API responses
# --------------------------------------------------

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

hours = sorted(data.keys(), key=lambda x: int(x))

print("\n" + "=" * 70)
print("8-HOUR TEMPERATURE DATASET EXTRACTION")
print("=" * 70)

print(f"\nHours found: {len(hours)}")
print("Hours:", ", ".join(f"{hour}:00" for hour in hours))

# --------------------------------------------------
# Build tile-based dataset
# --------------------------------------------------

tiles = {}

for hour in hours:

    response = data[hour]

    activity_data = response.get("data", {})
    result = activity_data.get("result", {})
    map_data = result.get("map_data", {})
    features = map_data.get("features", [])

    print(f"\nProcessing {hour}:00")
    print(f"Features: {len(features)}")

    for feature in features:

        properties = feature.get("properties", {})

        tile_id = properties.get("tile_id")
        temperature = properties.get("average_temperature")

        if tile_id is None or temperature is None:
            continue

        if tile_id not in tiles:
            tiles[tile_id] = {
                "tile_id": tile_id
            }

        tiles[tile_id][f"{hour}:00"] = temperature

# --------------------------------------------------
# Sort tiles
# --------------------------------------------------

dataset = sorted(
    tiles.values(),
    key=lambda x: x["tile_id"]
)

# --------------------------------------------------
# Save CSV
# --------------------------------------------------

fieldnames = ["tile_id"] + [
    f"{hour}:00" for hour in hours
]

with open(
    OUTPUT_CSV,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(dataset)

# --------------------------------------------------
# Save JSON
# --------------------------------------------------

with open(
    OUTPUT_JSON,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        dataset,
        file,
        indent=2
    )

# --------------------------------------------------
# Summary
# --------------------------------------------------

print("\n" + "=" * 70)
print("DATASET CREATED")
print("=" * 70)

print(f"\nNumber of tiles: {len(dataset)}")
print(f"Number of hours: {len(hours)}")
print(f"Expected observations: {len(dataset) * len(hours)}")

print("\nOutput files:")
print(f"  {OUTPUT_CSV}")
print(f"  {OUTPUT_JSON}")

print("\nFirst 5 tiles:")

for tile in dataset[:5]:
    print(tile)

print("\n" + "=" * 70)
print("EXTRACTION COMPLETE")
print("=" * 70)