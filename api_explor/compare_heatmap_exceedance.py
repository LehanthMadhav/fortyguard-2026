import json

# Load original temperature heatmap
with open("heatmap_result.json", "r", encoding="utf-8") as file:
    heatmap_data = json.load(file)

# Load exceedance result
with open("exceedance_result.json", "r", encoding="utf-8") as file:
    exceedance_data = json.load(file)

temperature_features = (
    heatmap_data["data"]["result"]["map_data"]["features"]
)

exceedance_features = (
    exceedance_data["data"]["result"]["map_data"]["features"]
)

# Create lookup table for temperature
temperature_by_tile = {}

for feature in temperature_features:
    properties = feature.get("properties", {})

    tile_id = properties.get("tile_id")
    temperature = properties.get("average_temperature")

    temperature_by_tile[tile_id] = temperature


print("Temperature tiles:", len(temperature_features))
print("Exceedance tiles:", len(exceedance_features))

print("\nFirst 10 tile comparisons:\n")

for feature in exceedance_features[:10]:

    properties = feature.get("properties", {})

    tile_id = properties.get("tile_id")
    exceedance = properties.get("value")

    temperature = temperature_by_tile.get(tile_id)

    print(
        f"Tile {tile_id:3} | "
        f"Temperature: {temperature} °C | "
        f"Exceedance: {exceedance}"
    )