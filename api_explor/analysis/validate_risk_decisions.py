import json
import os


# ============================================================
# FORTYGUARD RISK DECISION VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("FORTYGUARD RISK DECISION VALIDATION")
print("=" * 60)


# ============================================================
# PATH CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

INPUT_FILE = os.path.join(
    BASE_DIR,
    "analysis",
    "risk_decision_results.json"
)


# ============================================================
# LOAD RESULTS
# ============================================================

print("\nLoading risk decision results...")

try:
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    print("Decision results loaded successfully.")

except FileNotFoundError:
    print("\nERROR: File not found:")
    print(INPUT_FILE)
    raise SystemExit(1)

except json.JSONDecodeError:
    print("\nERROR: Invalid JSON.")
    raise SystemExit(1)


# ============================================================
# BASIC STRUCTURE VALIDATION
# ============================================================

required_keys = [
    "analysis_type",
    "input_file",
    "dataset_summary",
    "decision_distribution",
    "top_risk_tiles",
    "all_decisions"
]

print("\nChecking result structure...")

missing_keys = []

for key in required_keys:

    if key in data:
        print(f"  [OK] {key}")
    else:
        print(f"  [MISSING] {key}")
        missing_keys.append(key)


if missing_keys:

    print("\nERROR: Required fields are missing.")
    raise SystemExit(1)


# ============================================================
# EXTRACT DATA
# ============================================================

all_decisions = data["all_decisions"]
top_risk_tiles = data["top_risk_tiles"]
summary = data["dataset_summary"]
distribution = data["decision_distribution"]


# ============================================================
# TILE COUNT VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("DATASET VALIDATION")
print("=" * 60)

tiles_processed = summary.get("tiles_processed", 0)
tiles_skipped = summary.get("tiles_skipped", 0)

print(f"\nTiles processed : {tiles_processed}")
print(f"Tiles skipped   : {tiles_skipped}")
print(f"Decision records: {len(all_decisions)}")


if tiles_processed == 150:
    print("[OK] All 150 tiles processed.")
else:
    print("[WARNING] Expected 150 tiles.")


# ============================================================
# DECISION VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("DECISION VALIDATION")
print("=" * 60)


valid_decisions = {
    "IMMEDIATE_ALERT",
    "HIGH_PRIORITY_MONITORING",
    "ENHANCED_MONITORING",
    "NORMAL_MONITORING"
}

valid_priorities = {
    "CRITICAL",
    "HIGH",
    "MEDIUM",
    "LOW"
}

valid_risk_levels = {
    "CRITICAL",
    "HIGH",
    "MEDIUM",
    "LOW"
}


invalid_records = []

for item in all_decisions:

    tile_id = item.get("tile_id")

    decision = item.get("decision")
    priority = item.get("priority")
    risk_level = item.get("risk_level")

    if decision not in valid_decisions:
        invalid_records.append(
            f"Tile {tile_id}: invalid decision"
        )

    if priority not in valid_priorities:
        invalid_records.append(
            f"Tile {tile_id}: invalid priority"
        )

    if risk_level not in valid_risk_levels:
        invalid_records.append(
            f"Tile {tile_id}: invalid risk level"
        )


if not invalid_records:

    print("[OK] All decision values are valid.")

else:

    print("\nINVALID RECORDS:")

    for error in invalid_records:
        print(" -", error)


# ============================================================
# TEMPERATURE VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("TEMPERATURE DATA VALIDATION")
print("=" * 60)


temperature_errors = []

for item in all_decisions:

    tile_id = item.get("tile_id")

    peak = item.get("peak_temperature")
    change = item.get("temperature_change")

    if not isinstance(peak, (int, float)):
        temperature_errors.append(
            f"Tile {tile_id}: invalid peak temperature"
        )

    if not isinstance(change, (int, float)):
        temperature_errors.append(
            f"Tile {tile_id}: invalid temperature change"
        )


if not temperature_errors:

    print("[OK] Temperature values are numeric.")

else:

    print("\nTEMPERATURE ERRORS:")

    for error in temperature_errors:
        print(" -", error)


# ============================================================
# ZERO PEAK TEMPERATURE CHECK
# ============================================================

zero_peak_tiles = []

for item in all_decisions:

    if item.get("peak_temperature", 0) == 0:

        zero_peak_tiles.append(
            item.get("tile_id")
        )


if zero_peak_tiles:

    print(
        f"\n[WARNING] {len(zero_peak_tiles)} "
        "tiles have peak temperature = 0."
    )

    print(
        "Tiles:",
        zero_peak_tiles[:20]
    )

else:

    print(
        "\n[OK] No tiles have peak temperature = 0."
    )


# ============================================================
# DECISION LOGIC VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("RISK LOGIC VALIDATION")
print("=" * 60)


logic_errors = []

for item in all_decisions:

    tile_id = item.get("tile_id")

    risk_level = item.get("risk_level")
    score = item.get("risk_score", 0)
    decision = item.get("decision")

    # CRITICAL
    if risk_level == "CRITICAL" or score >= 5:

        if decision != "IMMEDIATE_ALERT":

            logic_errors.append(
                f"Tile {tile_id}: "
                f"CRITICAL risk without IMMEDIATE_ALERT"
            )

    # HIGH
    elif risk_level == "HIGH" or score >= 3:

        if decision != "HIGH_PRIORITY_MONITORING":

            logic_errors.append(
                f"Tile {tile_id}: "
                f"HIGH risk without HIGH_PRIORITY_MONITORING"
            )

    # MEDIUM
    elif risk_level == "MEDIUM" or score >= 2:

        if decision != "ENHANCED_MONITORING":

            logic_errors.append(
                f"Tile {tile_id}: "
                f"MEDIUM risk without ENHANCED_MONITORING"
            )

    # LOW
    else:

        if decision != "NORMAL_MONITORING":

            logic_errors.append(
                f"Tile {tile_id}: "
                f"LOW risk without NORMAL_MONITORING"
            )


if not logic_errors:

    print("[OK] Risk-to-decision logic is consistent.")

else:

    print("\nLOGIC ERRORS:")

    for error in logic_errors:
        print(" -", error)


# ============================================================
# DISTRIBUTION VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("DECISION DISTRIBUTION")
print("=" * 60)

for decision, count in distribution.items():

    print(
        f"{decision:<30} : {count}"
    )


distribution_total = sum(
    distribution.values()
)

print(
    f"\nDistribution total : {distribution_total}"
)

print(
    f"Decision records   : {len(all_decisions)}"
)


if distribution_total == len(all_decisions):

    print("[OK] Decision distribution matches records.")

else:

    print(
        "[WARNING] Distribution does not match "
        "decision records."
    )


# ============================================================
# TOP RISK VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("TOP RISK VALIDATION")
print("=" * 60)

print(
    f"\nTop risk records: {len(top_risk_tiles)}"
)

if len(top_risk_tiles) <= 10:

    print("[OK] Top risk list contains at most 10 tiles.")

else:

    print("[WARNING] More than 10 top-risk records found.")


# ============================================================
# DISPLAY TOP 10
# ============================================================

print("\n" + "=" * 60)
print("TOP RISK TILES")
print("=" * 60)

for index, item in enumerate(
    top_risk_tiles,
    start=1
):

    print(
        f"\n{index}. "
        f"Tile {item.get('tile_id')} | "
        f"Risk: {item.get('risk_level')} | "
        f"Score: {item.get('risk_score')}"
    )

    print(
        f"   Peak Temperature: "
        f"{item.get('peak_temperature', 0):.4f} °C"
    )

    print(
        f"   Temperature Change: "
        f"{item.get('temperature_change', 0):+.4f} °C"
    )

    print(
        f"   Decision: "
        f"{item.get('decision')}"
    )

    print(
        f"   Priority: "
        f"{item.get('priority')}"
    )


# ============================================================
# FINAL VALIDATION
# ============================================================

print("\n" + "=" * 60)
print("VALIDATION SUMMARY")
print("=" * 60)

total_errors = (
    len(missing_keys)
    + len(invalid_records)
    + len(temperature_errors)
    + len(logic_errors)
)


if total_errors == 0 and not zero_peak_tiles:

    print("\nSTATUS: PASS")
    print("Risk decision output passed validation.")

else:

    print("\nSTATUS: REVIEW REQUIRED")

    print(
        f"Structure errors : {len(missing_keys)}"
    )

    print(
        f"Decision errors  : {len(invalid_records)}"
    )

    print(
        f"Temperature errors: {len(temperature_errors)}"
    )

    print(
        f"Logic errors     : {len(logic_errors)}"
    )

    print(
        f"Zero-temp tiles  : {len(zero_peak_tiles)}"
    )


print("\n" + "=" * 60)
print("RISK DECISION VALIDATION COMPLETE")
print("=" * 60)