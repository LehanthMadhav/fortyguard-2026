import json
import os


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

ANALYSIS_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "temperature_analysis_results.json"
)


EXPECTED_HOURS = [
    "10:00",
    "11:00",
    "12:00",
    "13:00",
    "14:00",
    "15:00",
    "16:00",
    "17:00"
]

EXPECTED_TILE_COUNT = 150


# ============================================================
# LOAD JSON
# ============================================================

def load_json(file_path):

    if not os.path.exists(file_path):

        print("\nERROR: File not found:")
        print(file_path)

        return None

    try:

        with open(
            file_path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except json.JSONDecodeError as error:

        print("\nERROR: Invalid JSON:")
        print(error)

        return None


# ============================================================
# VALIDATE RAW 8-HOUR DATASET
# ============================================================

def validate_dataset(dataset):

    print("\n" + "=" * 65)
    print("8-HOUR DATASET VALIDATION")
    print("=" * 65)

    # --------------------------------------------------------
    # Dataset type
    # --------------------------------------------------------

    print(
        f"\nDataset type: {type(dataset).__name__}"
    )

    if not isinstance(dataset, list):

        print(
            "\nERROR: Expected the dataset to be a list "
            "of tile records."
        )

        return False

    print(
        f"Tile records found: {len(dataset)}"
    )

    # --------------------------------------------------------
    # Tile count
    # --------------------------------------------------------

    if len(dataset) == EXPECTED_TILE_COUNT:

        print(
            f"[OK] Exactly {EXPECTED_TILE_COUNT} tiles found."
        )

    else:

        print(
            f"[WARNING] Expected "
            f"{EXPECTED_TILE_COUNT} tiles, "
            f"found {len(dataset)}."
        )

    # --------------------------------------------------------
    # Required hours
    # --------------------------------------------------------

    print("\nExpected hours:")

    for hour in EXPECTED_HOURS:
        print(f"  - {hour}")

    # --------------------------------------------------------
    # Tile IDs
    # --------------------------------------------------------

    tile_ids = []

    for record in dataset:

        if not isinstance(record, dict):
            continue

        tile_id = record.get("tile_id")

        if tile_id is not None:
            tile_ids.append(tile_id)

    # Duplicate IDs
    duplicates = (
        len(tile_ids)
        - len(set(tile_ids))
    )

    if duplicates == 0:

        print(
            "\n[OK] No duplicate tile IDs found."
        )

    else:

        print(
            f"\n[WARNING] {duplicates} duplicate "
            f"tile ID(s) found."
        )

    # --------------------------------------------------------
    # Per-tile hour validation
    # --------------------------------------------------------

    missing_hours = []
    invalid_records = []
    missing_values = []

    for record in dataset:

        if not isinstance(record, dict):

            invalid_records.append(record)

            continue

        tile_id = record.get(
            "tile_id",
            "UNKNOWN"
        )

        for hour in EXPECTED_HOURS:

            if hour not in record:

                missing_hours.append(
                    (tile_id, hour)
                )

            else:

                value = record.get(hour)

                if not isinstance(
                    value,
                    (int, float)
                ):

                    missing_values.append(
                        (tile_id, hour, value)
                    )

    # --------------------------------------------------------
    # Report missing hours
    # --------------------------------------------------------

    if not missing_hours:

        print(
            "[OK] Every tile contains all 8 hours."
        )

    else:

        print(
            f"[WARNING] "
            f"{len(missing_hours)} missing "
            f"hour entries found."
        )

        for item in missing_hours[:10]:

            print(
                f"  Tile {item[0]} → "
                f"missing {item[1]}"
            )

    # --------------------------------------------------------
    # Report invalid temperature values
    # --------------------------------------------------------

    if not missing_values:

        print(
            "[OK] All temperature values are numeric."
        )

    else:

        print(
            f"[WARNING] "
            f"{len(missing_values)} invalid "
            f"temperature values found."
        )

        for item in missing_values[:10]:

            print(
                f"  Tile {item[0]} → "
                f"{item[1]} = {item[2]}"
            )

    # --------------------------------------------------------
    # Valid tile records
    # --------------------------------------------------------

    if not invalid_records:

        print(
            "[OK] All records have valid dictionary structure."
        )

    else:

        print(
            f"[WARNING] "
            f"{len(invalid_records)} invalid tile records found."
        )

    # --------------------------------------------------------
    # Observation count
    # --------------------------------------------------------

    valid_observations = 0

    for record in dataset:

        if not isinstance(record, dict):
            continue

        for hour in EXPECTED_HOURS:

            value = record.get(hour)

            if isinstance(
                value,
                (int, float)
            ):

                valid_observations += 1

    expected_observations = (
        EXPECTED_TILE_COUNT
        * len(EXPECTED_HOURS)
    )

    print("\nObservation count:")
    print(
        f"  Expected: {expected_observations}"
    )
    print(
        f"  Found:    {valid_observations}"
    )

    if valid_observations == expected_observations:

        print(
            "[OK] Exactly 1,200 temperature "
            "observations found."
        )

    else:

        print(
            "[WARNING] Observation count does "
            "not match expectation."
        )

    # --------------------------------------------------------
    # Overall dataset result
    # --------------------------------------------------------

    dataset_valid = (
        len(dataset) == EXPECTED_TILE_COUNT
        and not missing_hours
        and not missing_values
        and not invalid_records
        and duplicates == 0
        and valid_observations == expected_observations
    )

    print("\nDataset validation result:")

    if dataset_valid:

        print("STATUS: PASS")

    else:

        print("STATUS: REVIEW REQUIRED")

    return dataset_valid


# ============================================================
# VALIDATE ANALYSIS RESULTS
# ============================================================

def validate_analysis_file(analysis):

    print("\n" + "=" * 65)
    print("TEMPERATURE ANALYSIS RESULT VALIDATION")
    print("=" * 65)

    if not isinstance(
        analysis,
        dict
    ):

        print(
            "\nERROR: Analysis result is not a dictionary."
        )

        return False

    # --------------------------------------------------------
    # Required sections
    # --------------------------------------------------------

    required_sections = [
        "dataset_summary",
        "overall_statistics",
        "hourly_statistics",
        "key_tiles",
        "peak_hour_distribution",
        "top_10_hottest_tiles",
        "top_10_increase_tiles",
        "tile_analysis"
    ]

    missing_sections = []

    print("\nChecking required sections:")

    for section in required_sections:

        if section in analysis:

            print(
                f"  [OK] {section}"
            )

        else:

            print(
                f"  [MISSING] {section}"
            )

            missing_sections.append(section)

    # --------------------------------------------------------
    # Dataset summary
    # --------------------------------------------------------

    summary = analysis.get(
        "dataset_summary"
    )

    if isinstance(
        summary,
        dict
    ):

        print("\nDataset Summary:")

        print(
            f"  Tiles: "
            f"{summary.get('number_of_tiles')}"
        )

        print(
            f"  Hours: "
            f"{summary.get('number_of_hours')}"
        )

        print(
            f"  Observations: "
            f"{summary.get('number_of_observations')}"
        )

        print(
            f"  Hours list: "
            f"{summary.get('hours')}"
        )

    else:

        print(
            "\n[WARNING] Dataset summary missing."
        )

    # --------------------------------------------------------
    # Hourly statistics
    # --------------------------------------------------------

    hourly_statistics = analysis.get(
        "hourly_statistics",
        {}
    )

    if isinstance(
        hourly_statistics,
        dict
    ):

        print(
            f"\nHourly statistics found: "
            f"{len(hourly_statistics)} hours"
        )

        for hour in EXPECTED_HOURS:

            if hour in hourly_statistics:

                print(
                    f"  [OK] {hour}"
                )

            else:

                print(
                    f"  [MISSING] {hour}"
                )

    # --------------------------------------------------------
    # Tile analysis
    # --------------------------------------------------------

    tile_analysis = analysis.get(
        "tile_analysis",
        []
    )

    print(
        f"\nTile analysis records: "
        f"{len(tile_analysis)}"
    )

    if len(tile_analysis) == EXPECTED_TILE_COUNT:

        print(
            "[OK] Tile analysis contains all 150 tiles."
        )

    else:

        print(
            "[WARNING] Tile analysis count "
            "does not equal 150."
        )

    # --------------------------------------------------------
    # Final result
    # --------------------------------------------------------

    analysis_valid = (
        not missing_sections
        and isinstance(
            summary,
            dict
        )
        and len(hourly_statistics) == 8
        and len(tile_analysis) == EXPECTED_TILE_COUNT
    )

    print("\nAnalysis validation result:")

    if analysis_valid:

        print("STATUS: PASS")

    else:

        print("STATUS: REVIEW REQUIRED")

    return analysis_valid


# ============================================================
# MAIN
# ============================================================

def main():

    print("\n" + "=" * 65)
    print(
        "FORTYGUARD TEMPERATURE ANALYSIS VALIDATION"
    )
    print("=" * 65)

    # --------------------------------------------------------
    # Validate raw dataset
    # --------------------------------------------------------

    print(
        "\nLoading 8-hour dataset..."
    )

    dataset = load_json(
        DATASET_FILE
    )

    if dataset is None:

        return

    print(
        "✓ 8-hour dataset loaded successfully."
    )

    dataset_pass = validate_dataset(
        dataset
    )

    # --------------------------------------------------------
    # Validate analysis results
    # --------------------------------------------------------

    print(
        "\nLoading temperature analysis results..."
    )

    analysis = load_json(
        ANALYSIS_FILE
    )

    if analysis is None:

        return

    print(
        "✓ Temperature analysis results "
        "loaded successfully."
    )

    analysis_pass = validate_analysis_file(
        analysis
    )

    # --------------------------------------------------------
    # Overall result
    # --------------------------------------------------------

    print("\n" + "=" * 65)
    print("FINAL VALIDATION RESULT")
    print("=" * 65)

    if dataset_pass and analysis_pass:

        print(
            "\nSTATUS: PASS"
        )

        print(
            "The 8-hour dataset and "
            "temperature analysis are valid."
        )

    else:

        print(
            "\nSTATUS: REVIEW REQUIRED"
        )

        print(
            "One or more validation checks "
            "did not pass."
        )

    print(
        "\nNo data was modified."
    )


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()