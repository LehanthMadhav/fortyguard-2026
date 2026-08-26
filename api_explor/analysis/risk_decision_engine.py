import json
import os


# ============================================================
# FORTYGUARD RISK DECISION ENGINE
# ============================================================

print("\n" + "=" * 60)
print("FORTYGUARD RISK DECISION ENGINE")
print("=" * 60)


# ============================================================
# PATH CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

RISK_FILE = os.path.join(
    BASE_DIR,
    "analysis",
    "risk_anomaly_results.json"
)

OUTPUT_FILE = os.path.join(
    BASE_DIR,
    "analysis",
    "risk_decision_results.json"
)


# ============================================================
# LOAD RISK ANALYSIS
# ============================================================

print("\nLoading risk & anomaly results...")

try:
    with open(RISK_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    print("Risk analysis file loaded successfully.")

except FileNotFoundError:
    print("\nERROR: Risk analysis file not found:")
    print(RISK_FILE)
    raise SystemExit(1)

except json.JSONDecodeError:
    print("\nERROR: Invalid JSON file.")
    raise SystemExit(1)


print("Dataset format:", type(data).__name__)


# ============================================================
# EXTRACT TILE DATA
# ============================================================

all_tiles = data.get("all_tiles", [])

if not all_tiles:
    print("\nERROR: 'all_tiles' data not found or empty.")
    print("\nAvailable keys:")

    if isinstance(data, dict):
        for key in data.keys():
            print(" -", key)

    raise SystemExit(1)


print("Valid tiles detected:", len(all_tiles))


# ============================================================
# DECISION RULES
# ============================================================

def make_decision(tile):
    """
    Convert risk/anomaly information into an operational decision.
    """

    risk_level = str(
        tile.get("risk_level", "LOW")
    ).upper()

    score = tile.get("risk_score", 0)

    peak_temperature = tile.get("peak_temperature")

    if peak_temperature is None:
        peak_temperature = tile.get("max_temperature")

    if peak_temperature is None:
        peak_temperature = tile.get("maximum_temperature")

    if peak_temperature is None:
        peak_temperature = 0.0


    temperature_change = tile.get("total_change")

    if temperature_change is None:
        temperature_change = tile.get("temperature_change")

    if temperature_change is None:
        temperature_change = 0.0

    reasons = tile.get("reasons", [])

    # Normalize reasons
    if isinstance(reasons, str):
        reasons = [reasons]

    temperatures = tile.get("temperatures", [])
    minimum_temperature = tile.get("min_temperature", 0.0)
    maximum_temperature = tile.get(
        "max_temperature",
        peak_temperature
    )
    mean_temperature = tile.get("mean_temperature", 0.0)
    maximum_rise = tile.get("maximum_rise", 0.0)

    if not reasons:
        reasons = tile.get("risk_reasons", [])

    if isinstance(reasons, str):
        reasons = [reasons]

    # --------------------------------------------------------
    # CRITICAL
    # --------------------------------------------------------

    if risk_level == "CRITICAL" or score >= 5:

        decision = "IMMEDIATE_ALERT"
        priority = "CRITICAL"
        action = (
            "Immediate inspection and intervention required."
        )

    # --------------------------------------------------------
    # HIGH
    # --------------------------------------------------------

    elif risk_level == "HIGH" or score >= 3:

        decision = "HIGH_PRIORITY_MONITORING"
        priority = "HIGH"
        action = (
            "Increase monitoring frequency and inspect the area."
        )

    # --------------------------------------------------------
    # MEDIUM
    # --------------------------------------------------------

    elif risk_level == "MEDIUM" or score >= 2:

        decision = "ENHANCED_MONITORING"
        priority = "MEDIUM"
        action = (
            "Continue monitoring and investigate abnormal trends."
        )

    # --------------------------------------------------------
    # LOW
    # --------------------------------------------------------

    else:

        decision = "NORMAL_MONITORING"
        priority = "LOW"
        action = (
            "Continue normal monitoring."
        )

    return {
        "tile_id": tile.get("tile_id"),
        "risk_level": risk_level,
        "risk_score": score,
        "peak_temperature": peak_temperature,
        "temperature_change": temperature_change,
        "temperatures": temperatures,
        "minimum_temperature": minimum_temperature,
        "maximum_temperature": maximum_temperature,
        "mean_temperature": mean_temperature,
        "maximum_rise": maximum_rise,
        "reasons": reasons,
        "decision": decision,
        "priority": priority,
        "recommended_action": action
    }


# ============================================================
# PROCESS ALL TILES
# ============================================================

decisions = []

for tile in all_tiles:

    if not isinstance(tile, dict):
        continue

    decision = make_decision(tile)

    decisions.append(decision)


# ============================================================
# DECISION DISTRIBUTION
# ============================================================

distribution = {
    "IMMEDIATE_ALERT": 0,
    "HIGH_PRIORITY_MONITORING": 0,
    "ENHANCED_MONITORING": 0,
    "NORMAL_MONITORING": 0
}

for item in decisions:

    decision = item["decision"]

    if decision in distribution:
        distribution[decision] += 1


# ============================================================
# SORT BY RISK
# ============================================================

priority_order = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1
}

decisions.sort(
    key=lambda x: (
        priority_order.get(x["priority"], 0),
        x["risk_score"],
        x["peak_temperature"]
    ),
    reverse=True
)


# ============================================================
# TOP RISK AREAS
# ============================================================

top_risk_decisions = decisions[:10]


# ============================================================
# OUTPUT
# ============================================================

result = {

    "analysis_type": "risk_decision_engine",

    "input_file": "risk_anomaly_results.json",

    "dataset_summary": {
        "tiles_processed": len(decisions),
        "tiles_skipped": len(all_tiles) - len(decisions)
    },

    "decision_distribution": distribution,

    "top_risk_tiles": top_risk_decisions,

    "all_decisions": decisions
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
        result,
        file,
        indent=2
    )


# ============================================================
# DISPLAY SUMMARY
# ============================================================

print("\n" + "=" * 60)
print("RISK DECISION SUMMARY")
print("=" * 60)

print(
    f"\nTiles processed : {len(decisions)}"
)

print(
    f"Immediate alerts : "
    f"{distribution['IMMEDIATE_ALERT']}"
)

print(
    f"High priority    : "
    f"{distribution['HIGH_PRIORITY_MONITORING']}"
)

print(
    f"Enhanced monitor : "
    f"{distribution['ENHANCED_MONITORING']}"
)

print(
    f"Normal monitor   : "
    f"{distribution['NORMAL_MONITORING']}"
)


# ============================================================
# TOP 10
# ============================================================

print("\n" + "=" * 60)
print("TOP 10 RISK DECISIONS")
print("=" * 60)

for index, item in enumerate(top_risk_decisions, start=1):

    print(
        f"\n{index}. "
        f"Tile {item['tile_id']} | "
        f"Priority: {item['priority']} | "
        f"Decision: {item['decision']}"
    )

    print(
        f"   Risk Score: {item['risk_score']}"
    )

    print(
        f"   Peak Temperature: "
        f"{item['peak_temperature']:.4f} °C"
    )

    print(
        f"   Temperature Change: "
        f"{item['temperature_change']:+.4f} °C"
    )

    print(
        f"   Action: "
        f"{item['recommended_action']}"
    )


# ============================================================
# COMPLETE
# ============================================================

print("\n" + "=" * 60)
print("RISK DECISION ENGINE COMPLETE")
print("=" * 60)

print("\nResults saved to:")
print(OUTPUT_FILE)