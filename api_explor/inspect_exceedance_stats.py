import json

with open("exceedance_result.json", "r", encoding="utf-8") as file:
    data = json.load(file)

features = data["data"]["result"]["map_data"]["features"]

values = []

for feature in features:
    properties = feature.get("properties", {})
    value = properties.get("value")

    if value is not None:
        values.append(value)

print("Total values:", len(values))

print("Minimum:", min(values))
print("Maximum:", max(values))
print("Mean:", sum(values) / len(values))

print("\nNegative values:", sum(v < 0 for v in values))
print("Zero values:", sum(v == 0 for v in values))
print("Positive values:", sum(v > 0 for v in values))

print("\nFirst 20 values:")
for i, value in enumerate(values[:20]):
    print(f"Tile {i}: {value}")

print("\nLast 10 values:")
start = max(0, len(values) - 10)

for i in range(start, len(values)):
    print(f"Tile {i}: {values[i]}")