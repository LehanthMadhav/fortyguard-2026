import json
import os


# ============================================================
# FORTYGUARD AUTOMATED PIPELINE
# ============================================================

print("\n" + "=" * 60)
print("FORTYGUARD AUTOMATED ANALYSIS PIPELINE")
print("=" * 60)


# ============================================================
# PATH CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ANALYSIS_DIR = os.path.join(
    BASE_DIR,
    "analysis"
)


# ============================================================
# INPUT / OUTPUT FILES
# ============================================================

TEMPERATURE_RESULTS = os.path.join(
    ANALYSIS_DIR,
    "temperature_analysis_results.json"
)

RISK_RESULTS = os.path.join(
    ANALYSIS_DIR,
    "risk_anomaly_results.json"
)

DECISION_RESULTS = os.path.join(
    ANALYSIS_DIR,
    "risk_decision_results.json"
)


# ============================================================
# CHECK EXISTING ANALYSIS RESULTS
# ============================================================

print("\nChecking existing analysis results...")


files = {
    "Temperature Analysis":
        TEMPERATURE_RESULTS,

    "Risk & Anomaly Analysis":
        RISK_RESULTS,

    "Risk Decision Engine":
        DECISION_RESULTS
}


for name, path in files.items():

    if os.path.exists(path):

        print(f"[OK] {name}")

    else:

        print(f"[MISSING] {name}")


# ============================================================
# LOAD FINAL DECISION RESULTS
# ============================================================

print("\nLoading final risk decisions...")


if not os.path.exists(DECISION_RESULTS):

    print("\nERROR: Risk decision results not found.")

    raise SystemExit(1)


with open(
    DECISION_RESULTS,
    "r",
    encoding="utf-8"
) as file:

    decision_data = json.load(file)


# ============================================================
# DISPLAY SUMMARY
# ============================================================

distribution = decision_data.get(
    "decision_distribution",
    {}
)


print("\n" + "=" * 60)
print("CURRENT FORTYGUARD RISK SUMMARY")
print("=" * 60)


print(
    "\nImmediate Alerts :",
    distribution.get("IMMEDIATE_ALERT", 0)
)

print(
    "High Priority   :",
    distribution.get("HIGH_PRIORITY_MONITORING", 0)
)

print(
    "Enhanced Monitor:",
    distribution.get("ENHANCED_MONITORING", 0)
)

print(
    "Normal Monitor  :",
    distribution.get("NORMAL_MONITORING", 0)
)


# ============================================================
# TOP RISK AREAS
# ============================================================

top_risks = decision_data.get(
    "top_risk_tiles",
    []
)


print("\n" + "=" * 60)
print("TOP RISK AREAS")
print("=" * 60)


for index, item in enumerate(
    top_risks[:10],
    start=1
):

    print(
        f"{index}. "
        f"Tile {item.get('tile_id')} | "
        f"Priority: {item.get('priority')} | "
        f"Decision: {item.get('decision')}"
    )


# ============================================================
# COMPLETE
# ============================================================

print("\n" + "=" * 60)
print("PIPELINE TEST COMPLETE")
print("=" * 60)