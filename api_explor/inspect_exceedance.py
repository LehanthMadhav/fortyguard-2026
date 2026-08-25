import json

with open("exceedance_result.json", "r", encoding="utf-8") as file:
    data = json.load(file)

result = data["data"]["result"]

map_data = result["map_data"]
features = map_data["features"]

print("Total features:", len(features))
print("\nFirst 10 feature properties:\n")

for feature in features[:10]:
    print("Tile ID:", feature.get("properties", {}).get("tile_id"))
    print("Properties:", feature.get("properties"))
    print("-" * 60)