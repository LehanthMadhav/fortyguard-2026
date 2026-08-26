import json
import os
import statistics
from collections import Counter


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATASET_FILE = os.path.join(
    BASE_DIR,
    "8hour_temperature_dataset.json"
)

OUTPUT_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "risk_anomaly_results.json"
)


# ============================================================
# HEADER
# ============================================================

print("=" * 65)
print("FORTYGUARD RISK & ANOMALY DETECTION")
print("=" * 65)


# ============================================================
# LOAD DATASET
# ============================================================

print("\nLoading 8-hour temperature dataset...")

try:
    with open(DATASET_FILE, "r", encoding="utf-8") as file:
        dataset = json.load(file)

except FileNotFoundError:
    print("\nERROR: Dataset file not found:")
    print(DATASET_FILE)
    raise SystemExit(1)

except json.JSONDecodeError:
    print("\nERROR: Dataset contains invalid JSON.")
    raise SystemExit(1)


# ============================================================
# VALIDATE DATASET STRUCTURE
# ============================================================

if isinstance(dataset, dict):
    print("\nDataset format: dictionary")

    # Support possible wrapped dataset structures
    if "data" in dataset and isinstance(dataset["data"], list):
        dataset = dataset["data"]

    elif "tiles" in dataset and isinstance(dataset["tiles"], list):
        dataset = dataset["tiles"]

    else:
        print("ERROR: Dictionary dataset does not contain a tile list.")
        raise SystemExit(1)

elif isinstance(dataset, list):
    print("Dataset format: list")

else:
    print("ERROR: Unsupported dataset format.")
    raise SystemExit(1)


# ============================================================
# HOURS IN THE 8-HOUR EXPERIMENT
# ============================================================

hours = [
    "10:00",
    "11:00",
    "12:00",
    "13:00",
    "14:00",
    "15:00",
    "16:00",
    "17:00"
]


# ============================================================
# PREPARE TILE DATA
# ============================================================

tile_records = []

for record in dataset:

    if not isinstance(record, dict):
        continue

    tile_id = record.get("tile_id")

    if tile_id is None:
        continue

    temperatures = []

    for hour in hours:

        value = record.get(hour)

        if isinstance(value, (int, float)):
            temperatures.append(float(value))

    # We need at least two temperature observations
    if len(temperatures) < 2:
        continue

    # --------------------------------------------------------
    # Basic statistics
    # --------------------------------------------------------

    minimum = min(temperatures)
    maximum = max(temperatures)
    mean_temperature = statistics.mean(temperatures)

    # Temperature change from 10:00 to 17:00
    total_change = temperatures[-1] - temperatures[0]

    # --------------------------------------------------------
    # Hourly changes
    # --------------------------------------------------------

    hourly_changes = []

    for i in range(1, len(temperatures)):
        change = temperatures[i] - temperatures[i - 1]
        hourly_changes.append(change)

    maximum_rise = max(hourly_changes)
    maximum_drop = min(hourly_changes)

    maximum_absolute_change = max(
        abs(change)
        for change in hourly_changes
    )

    # --------------------------------------------------------
    # Peak temperature
    # --------------------------------------------------------

    max_index = temperatures.index(maximum)
    peak_hour = hours[max_index]

    # --------------------------------------------------------
    # Temperature variability
    # --------------------------------------------------------

    if len(temperatures) > 1:
        standard_deviation = statistics.stdev(temperatures)
    else:
        standard_deviation = 0.0

    # --------------------------------------------------------
    # Store tile analysis
    # --------------------------------------------------------

    tile_records.append({
        "tile_id": int(tile_id),
        "temperatures": temperatures,
        "min_temperature": round(minimum, 4),
        "max_temperature": round(maximum, 4),
        "mean_temperature": round(mean_temperature, 4),
        "total_change": round(total_change, 4),
        "maximum_rise": round(maximum_rise, 4),
        "maximum_drop": round(maximum_drop, 4),
        "maximum_absolute_change": round(
            maximum_absolute_change,
            4
        ),
        "peak_hour": peak_hour,
        "standard_deviation": round(
            standard_deviation,
            4
        )
    })


# ============================================================
# CHECK PROCESSED DATA
# ============================================================

if not tile_records:
    print("\nERROR: No valid tile records were found.")
    print("Check the structure of 8hour_temperature_dataset.json.")
    raise SystemExit(1)

print(f"\nValid tiles detected: {len(tile_records)}")


# ============================================================
# DATASET-LEVEL VALUES
# ============================================================

all_max_temperatures = [
    tile["max_temperature"]
    for tile in tile_records
]

all_total_changes = [
    tile["total_change"]
    for tile in tile_records
]

all_maximum_rises = [
    tile["maximum_rise"]
    for tile in tile_records
]


# ============================================================
# PERCENTILE FUNCTION
# ============================================================

def percentile(values, percentage):

    if not values:
        return 0.0

    sorted_values = sorted(values)

    index = (len(sorted_values) - 1) * percentage

    lower = int(index)
    upper = min(
        lower + 1,
        len(sorted_values) - 1
    )

    fraction = index - lower

    return (
        sorted_values[lower]
        + (
            sorted_values[upper]
            - sorted_values[lower]
        ) * fraction
    )


# ============================================================
# ANOMALY THRESHOLDS
# ============================================================

high_temperature_threshold = percentile(
    all_max_temperatures,
    0.95
)

rapid_rise_threshold = percentile(
    all_maximum_rises,
    0.95
)

large_change_threshold = percentile(
    [
        abs(value)
        for value in all_total_changes
    ],
    0.95
)


# ============================================================
# RISK CLASSIFICATION
# ============================================================

def classify_risk(tile):

    score = 0
    reasons = []

    # --------------------------------------------------------
    # High maximum temperature
    # --------------------------------------------------------

    if tile["max_temperature"] >= high_temperature_threshold:

        score += 2

        reasons.append(
            "Unusually high maximum temperature"
        )

    # --------------------------------------------------------
    # Rapid temperature increase
    # --------------------------------------------------------

    if tile["maximum_rise"] >= rapid_rise_threshold:

        score += 2

        reasons.append(
            "Rapid hourly temperature increase"
        )

    # --------------------------------------------------------
    # Large overall temperature change
    # --------------------------------------------------------

    if abs(tile["total_change"]) >= large_change_threshold:

        score += 2

        reasons.append(
            "Large temperature change during observation period"
        )

    # --------------------------------------------------------
    # High variability
    # --------------------------------------------------------

    if tile["standard_deviation"] >= 1.0:

        score += 1

        reasons.append(
            "High temperature variability"
        )

    # --------------------------------------------------------
    # Risk level
    # --------------------------------------------------------

    if score >= 5:

        risk_level = "CRITICAL"

    elif score >= 3:

        risk_level = "HIGH"

    elif score >= 2:

        risk_level = "MEDIUM"

    else:

        risk_level = "LOW"

    return score, risk_level, reasons


# ============================================================
# ANALYZE EVERY TILE
# ============================================================

for tile in tile_records:

    score, risk_level, reasons = classify_risk(tile)

    tile["risk_score"] = score
    tile["risk_level"] = risk_level
    tile["risk_reasons"] = reasons


# ============================================================
# SORT TILES BY RISK
# ============================================================

risk_priority = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1
}

tile_records.sort(
    key=lambda tile: (
        risk_priority[tile["risk_level"]],
        tile["risk_score"],
        tile["maximum_rise"],
        tile["max_temperature"]
    ),
    reverse=True
)


# ============================================================
# RISK DISTRIBUTION
# ============================================================

risk_distribution = Counter(
    tile["risk_level"]
    for tile in tile_records
)


# ============================================================
# TOP RISK TILES
# ============================================================

top_risk_tiles = tile_records[:10]


# ============================================================
# DATASET SUMMARY
# ============================================================

summary = {

    "number_of_tiles":
        len(tile_records),

    "number_of_hours":
        len(hours),

    "hours":
        hours,

    "total_observations":
        len(tile_records) * len(hours),

    "temperature_threshold_95_percentile":
        round(
            high_temperature_threshold,
            4
        ),

    "rapid_rise_threshold_95_percentile":
        round(
            rapid_rise_threshold,
            4
        ),

    "large_change_threshold_95_percentile":
        round(
            large_change_threshold,
            4
        ),

    "risk_distribution":
        dict(risk_distribution)
}


# ============================================================
# FINAL RESULT
# ============================================================

results = {

    "analysis_type":
        "temperature_risk_anomaly_detection",

    "methodology": {

        "description":
            "Relative anomaly detection using the collected "
            "8-hour temperature dataset.",

        "temperature_anomaly":
            "Tiles in the upper 5 percent of maximum temperature.",

        "rapid_rise_anomaly":
            "Tiles in the upper 5 percent of hourly temperature increase.",

        "large_change_anomaly":
            "Tiles in the upper 5 percent of absolute total temperature change.",

        "risk_scoring":
            "Risk score combines high temperature, rapid increase, "
            "large change and temperature variability."
    },

    "summary":
        summary,

    "top_risk_tiles":
        top_risk_tiles,

    "all_tiles":
        tile_records
}


# ============================================================
# SAVE RESULTS
# ============================================================

with open(
    OUTPUT_FILE,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        results,
        file,
        indent=2
    )


# ============================================================
# TERMINAL REPORT
# ============================================================

print("\n" + "=" * 65)
print("RISK & ANOMALY ANALYSIS SUMMARY")
print("=" * 65)

print(
    f"\nTiles analyzed      : "
    f"{len(tile_records)}"
)

print(
    f"Hours analyzed      : "
    f"{len(hours)}"
)

print(
    f"Total observations  : "
    f"{len(tile_records) * len(hours)}"
)


# ============================================================
# RISK DISTRIBUTION
# ============================================================

print("\nRisk distribution:")

for level in [
    "CRITICAL",
    "HIGH",
    "MEDIUM",
    "LOW"
]:

    print(
        f"{level:<10}: "
        f"{risk_distribution.get(level, 0)} tiles"
    )


# ============================================================
# THRESHOLDS
# ============================================================

print("\nDetection thresholds:")

print(
    f"95th percentile maximum temperature : "
    f"{high_temperature_threshold:.4f} °C"
)

print(
    f"95th percentile hourly rise         : "
    f"{rapid_rise_threshold:.4f} °C"
)

print(
    f"95th percentile total change        : "
    f"{large_change_threshold:.4f} °C"
)


# ============================================================
# TOP 10 RISK TILES
# ============================================================

print("\n" + "=" * 65)
print("TOP 10 RISK TILES")
print("=" * 65)

for index, tile in enumerate(
    top_risk_tiles,
    start=1
):

    print(
        f"{index:2}. "
        f"Tile {tile['tile_id']:3} | "
        f"Risk: {tile['risk_level']:<8} | "
        f"Score: {tile['risk_score']} | "
        f"Peak: {tile['max_temperature']:.4f} °C | "
        f"Change: {tile['total_change']:+.4f} °C"
    )

    if tile["risk_reasons"]:

        print(
            "    Reasons: "
            + "; ".join(
                tile["risk_reasons"]
            )
        )


# ============================================================
# COMPLETE
# ============================================================

print("\n" + "=" * 65)
print("RISK & ANOMALY DETECTION COMPLETE")
print("=" * 65)

print("\nResults saved to:")
print(OUTPUT_FILE)