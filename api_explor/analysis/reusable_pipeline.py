"""Reusable implementation of the validated FortyGuard temperature/risk flow.

The calculations intentionally mirror the existing standalone analysis scripts.
They are kept side-effect free so a live result can be processed without changing
the validated 8-hour files.
"""

from __future__ import annotations

import statistics
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any


class LiveAnalysisDataError(ValueError):
    """A FortyGuard result cannot be normalized into analysis input."""


class InsufficientObservationsError(LiveAnalysisDataError):
    """The unchanged temporal methodology needs two or more observations."""


def _hour_sort_key(hour: str) -> tuple[int, int, str]:
    try:
        hour_part, minute_part = hour.split(":", 1)
        return int(hour_part), int(minute_part), hour
    except (AttributeError, ValueError):
        return 99, 99, str(hour)


def _normalise_dataset(dataset: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    records = [dict(record) for record in dataset if isinstance(record, Mapping)]
    if not records:
        raise LiveAnalysisDataError("No valid tile records were supplied.")
    hours = sorted(
        {key for record in records for key in record if key != "tile_id"},
        key=_hour_sort_key,
    )
    if not hours:
        raise LiveAnalysisDataError("Tile records do not contain temperature observations.")
    return records, hours


def percentile(values: Sequence[float], percentage: float) -> float:
    """Same linear percentile calculation used by risk_anomaly_detection.py."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = (len(ordered) - 1) * percentage
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = index - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def process_temperature_data(dataset: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Calculate the temperature-analysis output without writing any files."""
    records, hours = _normalise_dataset(dataset)
    tile_analysis: list[dict[str, Any]] = []
    all_temperatures: list[float] = []
    hourly_statistics: dict[str, dict[str, float]] = {}

    for hour in hours:
        values = [float(record[hour]) for record in records if isinstance(record.get(hour), (int, float))]
        if values:
            hourly_statistics[hour] = {
                "minimum": round(min(values), 4),
                "maximum": round(max(values), 4),
                "mean": round(statistics.mean(values), 4),
            }
            all_temperatures.extend(values)

    for record in records:
        temperatures = {hour: float(record[hour]) for hour in hours if isinstance(record.get(hour), (int, float))}
        if not temperatures or record.get("tile_id") is None:
            continue
        values = list(temperatures.values())
        observed_hours = list(temperatures)
        changes = [values[index] - values[index - 1] for index in range(1, len(values))]
        tile_analysis.append({
            "tile_id": int(record["tile_id"]),
            "minimum_temperature": round(min(values), 4),
            "maximum_temperature": round(max(values), 4),
            "average_temperature": round(statistics.mean(values), 4),
            "first_hour_temperature": round(values[0], 4),
            "last_hour_temperature": round(values[-1], 4),
            "total_change": round(values[-1] - values[0], 4),
            "maximum_hourly_increase": round(max(changes) if changes else 0.0, 4),
            "maximum_hourly_decrease": round(min(changes) if changes else 0.0, 4),
            "peak_hour": max(temperatures, key=temperatures.get),
        })

    if not tile_analysis or not all_temperatures:
        raise LiveAnalysisDataError("No usable tile temperatures were supplied.")
    peak_distribution = Counter(tile["peak_hour"] for tile in tile_analysis)
    return {
        "dataset_summary": {
            "number_of_tiles": len(tile_analysis), "number_of_hours": len(hours),
            "number_of_observations": len(all_temperatures), "hours": hours,
        },
        "overall_statistics": {
            "minimum_temperature": round(min(all_temperatures), 4),
            "maximum_temperature": round(max(all_temperatures), 4),
            "average_temperature": round(statistics.mean(all_temperatures), 4),
        },
        "hourly_statistics": hourly_statistics,
        "key_tiles": {
            "hottest_tile": max(tile_analysis, key=lambda tile: tile["maximum_temperature"]),
            "coldest_tile": min(tile_analysis, key=lambda tile: tile["minimum_temperature"]),
            "largest_increase_tile": max(tile_analysis, key=lambda tile: tile["total_change"]),
            "largest_decrease_tile": min(tile_analysis, key=lambda tile: tile["total_change"]),
        },
        "peak_hour_distribution": dict(peak_distribution),
        "top_10_hottest_tiles": sorted(tile_analysis, key=lambda tile: tile["maximum_temperature"], reverse=True)[:10],
        "top_10_increase_tiles": sorted(tile_analysis, key=lambda tile: tile["total_change"], reverse=True)[:10],
        "tile_analysis": tile_analysis,
    }


def run_risk_anomaly_detection(dataset: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Run the unchanged relative-anomaly scoring from the validated script."""
    records, hours = _normalise_dataset(dataset)
    if len(hours) < 2:
        raise InsufficientObservationsError(
            "At least two FortyGuard observations are required to calculate temperature change and maximum rise."
        )
    tiles: list[dict[str, Any]] = []
    for record in records:
        if record.get("tile_id") is None:
            continue
        temperatures = [float(record[hour]) for hour in hours if isinstance(record.get(hour), (int, float))]
        if len(temperatures) < 2:
            continue
        changes = [temperatures[index] - temperatures[index - 1] for index in range(1, len(temperatures))]
        maximum = max(temperatures)
        tiles.append({
            "tile_id": int(record["tile_id"]), "temperatures": temperatures,
            "min_temperature": round(min(temperatures), 4), "max_temperature": round(maximum, 4),
            "mean_temperature": round(statistics.mean(temperatures), 4),
            "total_change": round(temperatures[-1] - temperatures[0], 4),
            "maximum_rise": round(max(changes), 4), "maximum_drop": round(min(changes), 4),
            "maximum_absolute_change": round(max(abs(change) for change in changes), 4),
            "peak_hour": hours[temperatures.index(maximum)],
            "standard_deviation": round(statistics.stdev(temperatures), 4),
        })
    if not tiles:
        raise LiveAnalysisDataError("No tiles contained at least two temperature observations.")

    high_temperature = percentile([tile["max_temperature"] for tile in tiles], 0.95)
    rapid_rise = percentile([tile["maximum_rise"] for tile in tiles], 0.95)
    large_change = percentile([abs(tile["total_change"]) for tile in tiles], 0.95)
    for tile in tiles:
        score, reasons = 0, []
        if tile["max_temperature"] >= high_temperature:
            score += 2; reasons.append("Unusually high maximum temperature")
        if tile["maximum_rise"] >= rapid_rise:
            score += 2; reasons.append("Rapid hourly temperature increase")
        if abs(tile["total_change"]) >= large_change:
            score += 2; reasons.append("Large temperature change during observation period")
        if tile["standard_deviation"] >= 1.0:
            score += 1; reasons.append("High temperature variability")
        tile["risk_score"] = score
        tile["risk_level"] = "CRITICAL" if score >= 5 else "HIGH" if score >= 3 else "MEDIUM" if score >= 2 else "LOW"
        tile["risk_reasons"] = reasons

    priority = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
    tiles.sort(key=lambda tile: (priority[tile["risk_level"]], tile["risk_score"], tile["maximum_rise"], tile["max_temperature"]), reverse=True)
    distribution = Counter(tile["risk_level"] for tile in tiles)
    return {
        "analysis_type": "temperature_risk_anomaly_detection",
        "summary": {
            "number_of_tiles": len(tiles), "number_of_hours": len(hours), "hours": hours,
            "total_observations": len(tiles) * len(hours),
            "temperature_threshold_95_percentile": round(high_temperature, 4),
            "rapid_rise_threshold_95_percentile": round(rapid_rise, 4),
            "large_change_threshold_95_percentile": round(large_change, 4),
            "risk_distribution": dict(distribution),
        },
        "top_risk_tiles": tiles[:10], "all_tiles": tiles,
    }


def _decision(tile: Mapping[str, Any]) -> dict[str, Any]:
    risk_level = str(tile.get("risk_level", "LOW")).upper()
    score = tile.get("risk_score", 0)
    peak = tile.get("peak_temperature", tile.get("max_temperature", tile.get("maximum_temperature", 0.0)))
    change = tile.get("total_change", tile.get("temperature_change", 0.0))
    reasons = tile.get("reasons") or tile.get("risk_reasons") or []
    if isinstance(reasons, str): reasons = [reasons]
    if risk_level == "CRITICAL" or score >= 5:
        decision, priority, action = "IMMEDIATE_ALERT", "CRITICAL", "Immediate inspection and intervention required."
    elif risk_level == "HIGH" or score >= 3:
        decision, priority, action = "HIGH_PRIORITY_MONITORING", "HIGH", "Increase monitoring frequency and inspect the area."
    elif risk_level == "MEDIUM" or score >= 2:
        decision, priority, action = "ENHANCED_MONITORING", "MEDIUM", "Continue monitoring and investigate abnormal trends."
    else:
        decision, priority, action = "NORMAL_MONITORING", "LOW", "Continue normal monitoring."
    return {
        "tile_id": tile.get("tile_id"), "risk_level": risk_level, "risk_score": score,
        "peak_temperature": peak, "temperature_change": change,
        "temperatures": tile.get("temperatures", []),
        "minimum_temperature": tile.get("min_temperature", 0.0),
        "maximum_temperature": tile.get("max_temperature", peak),
        "mean_temperature": tile.get("mean_temperature", 0.0),
        "maximum_rise": tile.get("maximum_rise", 0.0), "reasons": reasons,
        "decision": decision, "priority": priority, "recommended_action": action,
    }


def run_risk_decision_engine(risk_analysis: Mapping[str, Any]) -> dict[str, Any]:
    """Convert risk results to the existing operational decision structure."""
    source = risk_analysis.get("all_tiles")
    if not isinstance(source, list):
        raise LiveAnalysisDataError("Risk analysis does not contain all_tiles.")
    decisions = [_decision(tile) for tile in source if isinstance(tile, Mapping)]
    priority = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
    decisions.sort(key=lambda item: (priority[item["priority"]], item["risk_score"], item["peak_temperature"]), reverse=True)
    distribution = {key: 0 for key in ("IMMEDIATE_ALERT", "HIGH_PRIORITY_MONITORING", "ENHANCED_MONITORING", "NORMAL_MONITORING")}
    for item in decisions: distribution[item["decision"]] += 1
    return {
        "analysis_type": "risk_decision_engine", "input_file": "risk_anomaly_results.json",
        "dataset_summary": {"tiles_processed": len(decisions), "tiles_skipped": len(source) - len(decisions)},
        "decision_distribution": distribution, "top_risk_tiles": decisions[:10], "all_decisions": decisions,
    }


def extract_temperature_dataset(status_by_hour: Mapping[str, Mapping[str, Any]]) -> tuple[list[dict[str, Any]], dict[int, Any]]:
    """Extract the same tile/average_temperature records as extract_8hour_dataset.py."""
    tiles: dict[int, dict[str, Any]] = {}
    geometry: dict[int, Any] = {}
    for hour, response in status_by_hour.items():
        features = response.get("data", {}).get("result", {}).get("map_data", {}).get("features", [])
        if not isinstance(features, list):
            raise LiveAnalysisDataError(f"FortyGuard result for {hour} has invalid map_data.features.")
        for feature in features:
            properties = feature.get("properties", {}) if isinstance(feature, Mapping) else {}
            tile_id, temperature = properties.get("tile_id"), properties.get("average_temperature")
            if tile_id is None or not isinstance(temperature, (int, float)):
                continue
            tile_id = int(tile_id)
            tiles.setdefault(tile_id, {"tile_id": tile_id})[hour] = float(temperature)
            geometry[tile_id] = feature.get("geometry")
    if not tiles:
        raise LiveAnalysisDataError("No tile_id/average_temperature values were found in FortyGuard map_data.")
    return sorted(tiles.values(), key=lambda tile: tile["tile_id"]), geometry


def process_live_history(status_by_hour: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Run the complete validated pipeline for two or more live status results."""
    dataset, geometry = extract_temperature_dataset(status_by_hour)
    temperature = process_temperature_data(dataset)
    risk = run_risk_anomaly_detection(dataset)
    decisions = run_risk_decision_engine(risk)
    lookup = {int(tile["tile_id"]): tile for tile in decisions["all_decisions"]}
    features = [{"type": "Feature", "geometry": geometry[tile_id], "properties": lookup[tile_id]} for tile_id in sorted(lookup) if tile_id in geometry]
    return {
        "dataset": dataset, "temperature_analysis": temperature, "risk_analysis": risk,
        "decision_analysis": decisions, "enriched_geojson": {"type": "FeatureCollection", "features": features},
    }
