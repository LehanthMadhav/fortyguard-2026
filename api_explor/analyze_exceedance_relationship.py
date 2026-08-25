import json
import math

# -----------------------------
# Load temperature heatmap
# -----------------------------
with open("heatmap_result.json", "r", encoding="utf-8") as file:
    heatmap_data = json.load(file)

# -----------------------------
# Load exceedance heatmap
# -----------------------------
with open("exceedance_result.json", "r", encoding="utf-8") as file:
    exceedance_data = json.load(file)


temperature_features = (
    heatmap_data["data"]["result"]["map_data"]["features"]
)

exceedance_features = (
    exceedance_data["data"]["result"]["map_data"]["features"]
)


# -----------------------------
# Build temperature lookup
# -----------------------------
temperature_by_tile = {}

for feature in temperature_features:

    properties = feature.get("properties", {})

    tile_id = properties.get("tile_id")

    temperature = properties.get("average_temperature")

    if tile_id is not None and temperature is not None:
        temperature_by_tile[tile_id] = temperature


# -----------------------------
# Match both datasets
# -----------------------------
temperatures = []
exceedances = []

matched_tiles = 0

for feature in exceedance_features:

    properties = feature.get("properties", {})

    tile_id = properties.get("tile_id")
    exceedance = properties.get("value")

    if tile_id in temperature_by_tile and exceedance is not None:

        temperatures.append(temperature_by_tile[tile_id])
        exceedances.append(exceedance)

        matched_tiles += 1


# -----------------------------
# Basic statistics
# -----------------------------
print("\n========== DATASET SUMMARY ==========")

print("Temperature tiles:", len(temperature_features))
print("Exceedance tiles:", len(exceedance_features))
print("Matched tiles:", matched_tiles)

print("\nTemperature:")
print("Minimum:", min(temperatures))
print("Maximum:", max(temperatures))
print("Mean:", sum(temperatures) / len(temperatures))

print("\nExceedance:")
print("Minimum:", min(exceedances))
print("Maximum:", max(exceedances))
print("Mean:", sum(exceedances) / len(exceedances))


# -----------------------------
# Pearson correlation
# -----------------------------
mean_temp = sum(temperatures) / len(temperatures)
mean_exc = sum(exceedances) / len(exceedances)

numerator = sum(
    (t - mean_temp) * (e - mean_exc)
    for t, e in zip(temperatures, exceedances)
)

temp_variation = sum(
    (t - mean_temp) ** 2
    for t in temperatures
)

exc_variation = sum(
    (e - mean_exc) ** 2
    for e in exceedances
)

correlation = numerator / math.sqrt(
    temp_variation * exc_variation
)

print("\nPearson correlation:", correlation)


# -----------------------------
# Simple linear relationship
# y = mx + b
# -----------------------------
slope = numerator / temp_variation

intercept = mean_exc - slope * mean_temp

print("\nLinear relationship:")
print(f"Exceedance ≈ {slope:.6f} * Temperature + {intercept:.6f}")


# -----------------------------
# Negative / positive values
# -----------------------------
negative = sum(value < 0 for value in exceedances)
zero = sum(value == 0 for value in exceedances)
positive = sum(value > 0 for value in exceedances)

print("\nExceedance value distribution:")
print("Negative:", negative)
print("Zero:", zero)
print("Positive:", positive)


# -----------------------------
# Sample comparison
# -----------------------------
print("\n========== SAMPLE ==========")

for i in range(min(10, len(temperatures))):

    print(
        f"Tile {i:3} | "
        f"Temperature = {temperatures[i]:.4f} °C | "
        f"Exceedance = {exceedances[i]:.4f}"
    )