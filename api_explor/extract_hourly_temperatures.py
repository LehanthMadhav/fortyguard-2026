import json


def load_temperatures(filename):
    with open(filename, "r", encoding="utf-8") as file:
        data = json.load(file)

    features = (
        data
        .get("data", {})
        .get("result", {})
        .get("map_data", {})
        .get("features", [])
    )

    temperatures = {}

    for feature in features:
        properties = feature.get("properties", {})

        tile_id = properties.get("tile_id")
        temperature = properties.get("average_temperature")

        if tile_id is not None and temperature is not None:
            temperatures[tile_id] = temperature

    return temperatures


# Load both hourly datasets
temperature_10 = load_temperatures("temperature_10.json")
temperature_11 = load_temperatures("temperature_11.json")


print("\n========================================")
print("HOURLY TEMPERATURE EXTRACTION")
print("========================================")

print("10:00 tiles:", len(temperature_10))
print("11:00 tiles:", len(temperature_11))


# Find common tile IDs
common_tiles = sorted(
    set(temperature_10.keys()) &
    set(temperature_11.keys())
)

print("Matched tiles:", len(common_tiles))


print("\n========================================")
print("FIRST 10 TILE COMPARISON")
print("========================================")

for tile_id in common_tiles[:10]:

    temp_10 = temperature_10[tile_id]
    temp_11 = temperature_11[tile_id]

    difference = temp_11 - temp_10

    print(
        f"Tile {tile_id:3} | "
        f"10:00 = {temp_10:.4f} °C | "
        f"11:00 = {temp_11:.4f} °C | "
        f"Change = {difference:+.4f} °C"
    )


# Basic statistics
all_10 = list(temperature_10.values())
all_11 = list(temperature_11.values())

print("\n========================================")
print("STATISTICS")
print("========================================")

print("\n10:00")
print("Minimum:", min(all_10))
print("Maximum:", max(all_10))
print("Mean:", sum(all_10) / len(all_10))

print("\n11:00")
print("Minimum:", min(all_11))
print("Maximum:", max(all_11))
print("Mean:", sum(all_11) / len(all_11))