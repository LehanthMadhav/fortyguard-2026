import json
import statistics
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

DATASET_FILE = (
    Path(__file__).resolve().parent.parent
    / "8hour_temperature_dataset.json"
)

OUTPUT_FILE = (
    Path(__file__).resolve().parent
    / "temperature_analysis_results.json"
)


# ============================================================
# LOAD DATASET
# ============================================================

print("=" * 70)
print("FORTYGUARD 8-HOUR TEMPERATURE ANALYSIS")
print("=" * 70)

print("\nLoading dataset...")

with open(DATASET_FILE, "r", encoding="utf-8") as file:
    dataset = json.load(file)

print(f"Dataset loaded successfully.")
print(f"Number of tiles: {len(dataset)}")


# ============================================================
# DETERMINE TIME COLUMNS
# ============================================================

time_columns = [
    key
    for key in dataset[0].keys()
    if key != "tile_id"
]

time_columns.sort(
    key=lambda x: int(x.split(":")[0])
)

print(f"Hours available: {len(time_columns)}")
print("Hours:", ", ".join(time_columns))


# ============================================================
# OVERALL TEMPERATURE VALUES
# ============================================================

all_temperatures = []

for tile in dataset:

    for hour in time_columns:

        value = tile.get(hour)

        if value is not None:
            all_temperatures.append(float(value))


# ============================================================
# OVERALL STATISTICS
# ============================================================

overall_min = min(all_temperatures)
overall_max = max(all_temperatures)
overall_mean = statistics.mean(all_temperatures)


print("\n" + "-" * 70)
print("OVERALL TEMPERATURE STATISTICS")
print("-" * 70)

print(f"Minimum temperature : {overall_min:.4f} °C")
print(f"Maximum temperature : {overall_max:.4f} °C")
print(f"Average temperature : {overall_mean:.4f} °C")


# ============================================================
# HOURLY STATISTICS
# ============================================================

hourly_statistics = {}

print("\n" + "-" * 70)
print("HOURLY TEMPERATURE STATISTICS")
print("-" * 70)

for hour in time_columns:

    values = [
        float(tile[hour])
        for tile in dataset
        if tile.get(hour) is not None
    ]

    minimum = min(values)
    maximum = max(values)
    mean = statistics.mean(values)

    hourly_statistics[hour] = {
        "minimum": round(minimum, 4),
        "maximum": round(maximum, 4),
        "mean": round(mean, 4),
    }

    print(
        f"{hour} | "
        f"Min: {minimum:.4f} °C | "
        f"Max: {maximum:.4f} °C | "
        f"Mean: {mean:.4f} °C"
    )


# ============================================================
# TILE-LEVEL ANALYSIS
# ============================================================

tile_analysis = []

first_hour = time_columns[0]
last_hour = time_columns[-1]

for tile in dataset:

    tile_id = tile["tile_id"]

    temperatures = {
        hour: float(tile[hour])
        for hour in time_columns
        if tile.get(hour) is not None
    }

    values = list(temperatures.values())

    minimum = min(values)
    maximum = max(values)
    average = statistics.mean(values)

    first_temperature = temperatures[first_hour]
    last_temperature = temperatures[last_hour]

    total_change = last_temperature - first_temperature

    maximum_increase = 0
    maximum_decrease = 0

    for i in range(1, len(time_columns)):

        previous_hour = time_columns[i - 1]
        current_hour = time_columns[i]

        previous_temperature = temperatures[previous_hour]
        current_temperature = temperatures[current_hour]

        change = current_temperature - previous_temperature

        if change > maximum_increase:
            maximum_increase = change

        if change < maximum_decrease:
            maximum_decrease = change

    peak_hour = max(
        temperatures,
        key=temperatures.get
    )

    tile_analysis.append(
        {
            "tile_id": tile_id,
            "minimum_temperature": round(minimum, 4),
            "maximum_temperature": round(maximum, 4),
            "average_temperature": round(average, 4),
            "first_hour_temperature": round(first_temperature, 4),
            "last_hour_temperature": round(last_temperature, 4),
            "total_change": round(total_change, 4),
            "maximum_hourly_increase": round(maximum_increase, 4),
            "maximum_hourly_decrease": round(maximum_decrease, 4),
            "peak_hour": peak_hour,
        }
    )


# ============================================================
# HOTTEST TILE
# ============================================================

hottest_tile = max(
    tile_analysis,
    key=lambda x: x["maximum_temperature"]
)


# ============================================================
# COLDEST TILE
# ============================================================

coldest_tile = min(
    tile_analysis,
    key=lambda x: x["minimum_temperature"]
)


# ============================================================
# LARGEST TEMPERATURE INCREASE
# ============================================================

largest_increase_tile = max(
    tile_analysis,
    key=lambda x: x["total_change"]
)


# ============================================================
# LARGEST TEMPERATURE DECREASE
# ============================================================

largest_decrease_tile = min(
    tile_analysis,
    key=lambda x: x["total_change"]
)


# ============================================================
# DISPLAY TILE RESULTS
# ============================================================

print("\n" + "-" * 70)
print("KEY SPATIAL RESULTS")
print("-" * 70)

print(
    f"\nHottest tile:"
    f"\n  Tile ID: {hottest_tile['tile_id']}"
    f"\n  Maximum temperature: "
    f"{hottest_tile['maximum_temperature']:.4f} °C"
    f"\n  Peak hour: {hottest_tile['peak_hour']}"
)

print(
    f"\nColdest tile:"
    f"\n  Tile ID: {coldest_tile['tile_id']}"
    f"\n  Minimum temperature: "
    f"{coldest_tile['minimum_temperature']:.4f} °C"
)

print(
    f"\nLargest 8-hour increase:"
    f"\n  Tile ID: {largest_increase_tile['tile_id']}"
    f"\n  {first_hour}: "
    f"{largest_increase_tile['first_hour_temperature']:.4f} °C"
    f"\n  {last_hour}: "
    f"{largest_increase_tile['last_hour_temperature']:.4f} °C"
    f"\n  Change: "
    f"{largest_increase_tile['total_change']:+.4f} °C"
)

print(
    f"\nLargest 8-hour decrease:"
    f"\n  Tile ID: {largest_decrease_tile['tile_id']}"
    f"\n  Change: "
    f"{largest_decrease_tile['total_change']:+.4f} °C"
)


# ============================================================
# TOP 10 HOTTEST TILES
# ============================================================

top_10_hottest = sorted(
    tile_analysis,
    key=lambda x: x["maximum_temperature"],
    reverse=True
)[:10]

print("\n" + "-" * 70)
print("TOP 10 HOTTEST TILES")
print("-" * 70)

for index, tile in enumerate(top_10_hottest, start=1):

    print(
        f"{index:2}. "
        f"Tile {tile['tile_id']} | "
        f"Max: {tile['maximum_temperature']:.4f} °C | "
        f"Peak: {tile['peak_hour']}"
    )


# ============================================================
# TOP 10 FASTEST HEATING TILES
# ============================================================

top_10_increases = sorted(
    tile_analysis,
    key=lambda x: x["total_change"],
    reverse=True
)[:10]

print("\n" + "-" * 70)
print("TOP 10 TILES BY 8-HOUR TEMPERATURE INCREASE")
print("-" * 70)

for index, tile in enumerate(top_10_increases, start=1):

    print(
        f"{index:2}. "
        f"Tile {tile['tile_id']} | "
        f"Change: {tile['total_change']:+.4f} °C"
    )


# ============================================================
# PEAK HOUR DISTRIBUTION
# ============================================================

peak_hour_distribution = {}

for tile in tile_analysis:

    hour = tile["peak_hour"]

    peak_hour_distribution[hour] = (
        peak_hour_distribution.get(hour, 0) + 1
    )


print("\n" + "-" * 70)
print("PEAK TEMPERATURE HOUR DISTRIBUTION")
print("-" * 70)

for hour in time_columns:

    count = peak_hour_distribution.get(hour, 0)

    print(
        f"{hour} → {count} tiles"
    )


# ============================================================
# SAVE RESULTS
# ============================================================

analysis_results = {

    "dataset_summary": {
        "number_of_tiles": len(dataset),
        "number_of_hours": len(time_columns),
        "number_of_observations": len(all_temperatures),
        "hours": time_columns,
    },

    "overall_statistics": {
        "minimum_temperature": round(overall_min, 4),
        "maximum_temperature": round(overall_max, 4),
        "average_temperature": round(overall_mean, 4),
    },

    "hourly_statistics": hourly_statistics,

    "key_tiles": {
        "hottest_tile": hottest_tile,
        "coldest_tile": coldest_tile,
        "largest_increase_tile": largest_increase_tile,
        "largest_decrease_tile": largest_decrease_tile,
    },

    "peak_hour_distribution": peak_hour_distribution,

    "top_10_hottest_tiles": top_10_hottest,

    "top_10_increase_tiles": top_10_increases,

    "tile_analysis": tile_analysis,
}


with open(
    OUTPUT_FILE,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        analysis_results,
        file,
        indent=2
    )


# ============================================================
# COMPLETE
# ============================================================

print("\n" + "=" * 70)
print("TEMPERATURE ANALYSIS COMPLETE")
print("=" * 70)

print(
    f"\nAnalysis saved to:"
    f"\n{OUTPUT_FILE}"
)

print("\nNext phase: spatial intelligence + heat-risk analysis")