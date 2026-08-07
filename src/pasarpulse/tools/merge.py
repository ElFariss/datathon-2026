"""Asynchronous multimodal alignment and model-ready panel construction."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..utils import save_frame, save_json
from .prices import add_price_grid_and_features


def _load_frame(value: pd.DataFrame | str | Path | None) -> pd.DataFrame:
    if value is None:
        return pd.DataFrame()
    if isinstance(value, pd.DataFrame):
        return value.copy()
    path = Path(value)
    if not path.exists():
        return pd.DataFrame()
    return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)


def _groupwise_asof(
    left: pd.DataFrame,
    right: pd.DataFrame,
    *,
    by: list[str],
    left_on: str,
    right_on: str,
    suffix: str,
) -> pd.DataFrame:
    if right.empty:
        return left
    right_groups = {key if isinstance(key, tuple) else (key,): group for key, group in right.groupby(by, dropna=False)}
    parts: list[pd.DataFrame] = []
    for key, left_group in left.groupby(by, dropna=False, sort=False):
        key_tuple = key if isinstance(key, tuple) else (key,)
        right_group = right_groups.get(key_tuple)
        if right_group is None or right_group.empty:
            parts.append(left_group)
            continue
        right_payload = right_group.drop(columns=by, errors="ignore").sort_values(right_on)
        merged = pd.merge_asof(
            left_group.sort_values(left_on),
            right_payload,
            left_on=left_on,
            right_on=right_on,
            direction="backward",
            suffixes=("", suffix),
        )
        parts.append(merged)
    return pd.concat(parts, ignore_index=True) if parts else left


def _merge_production(panel: pd.DataFrame, production: pd.DataFrame, max_age_years: int) -> pd.DataFrame:
    if production.empty:
        for column in ("production_kg", "harvested_area_ha", "productivity_kg_per_ha", "production_year", "production_age_years"):
            panel[column] = np.nan
        return panel
    prod = production.copy()
    prod["province_code"] = prod["province_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
    prod["year"] = pd.to_numeric(prod["year"], errors="coerce").astype("Int64")
    prod["production_effective_date"] = pd.to_datetime(prod["year"].astype("string") + "-01-01", errors="coerce")
    keep = [
        "province_code", "commodity_code", "production_effective_date", "year",
        "production_kg", "harvested_area_ha", "productivity_kg_per_ha", "quality_flag",
    ]
    merged = _groupwise_asof(
        panel, prod[[column for column in keep if column in prod]],
        by=["province_code", "commodity_code"], left_on="date", right_on="production_effective_date", suffix="_production",
    )
    merged = merged.rename(columns={"year": "production_year", "quality_flag": "production_quality_flag"})
    merged["production_age_years"] = merged["date"].dt.year - pd.to_numeric(merged["production_year"], errors="coerce")
    stale = merged["production_age_years"].gt(max_age_years)
    feature_cols = ["production_kg", "harvested_area_ha", "productivity_kg_per_ha"]
    merged.loc[stale, feature_cols] = np.nan
    merged["production_status"] = np.select(
        [merged["production_kg"].isna(), stale], ["missing", "stale"], default="fresh"
    )
    return merged


def _merge_satellite(panel: pd.DataFrame, satellite: pd.DataFrame, max_carry_days: int) -> pd.DataFrame:
    satellite_features = [
        "ndvi_mean", "ndvi_std", "ndvi_p10", "ndvi_p90", "ndwi_mean",
        "valid_pixel_fraction", "ndvi_anomaly", "ndvi_zscore", "cloud_cover",
    ]
    if satellite.empty:
        for column in satellite_features + ["satellite_observation_date", "satellite_observation_age_days"]:
            panel[column] = np.nan
        panel["satellite_status"] = "missing"
        return panel
    sat = satellite.copy()
    if "date" not in sat:
        sat["date"] = pd.to_datetime(sat["datetime"], errors="coerce", utc=True).dt.tz_convert(None).dt.normalize()
    else:
        sat["date"] = pd.to_datetime(sat["date"], errors="coerce").dt.normalize()
    sat["province_code"] = sat.get("province_code", sat.get("zone_code")).astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
    sat = sat.sort_values(["province_code", "date"]).drop_duplicates(["province_code", "date"], keep="last")
    sat = sat.rename(columns={"date": "satellite_observation_date", "status": "satellite_source_status"})
    keep = ["province_code", "satellite_observation_date", "satellite_source_status", "satellite_quality"] + satellite_features
    merged = _groupwise_asof(
        panel, sat[[column for column in keep if column in sat]],
        by=["province_code"], left_on="date", right_on="satellite_observation_date", suffix="_satellite",
    )
    merged["satellite_observation_age_days"] = (merged["date"] - merged["satellite_observation_date"]).dt.days
    stale = merged["satellite_observation_age_days"].gt(max_carry_days)
    existing_features = [column for column in satellite_features if column in merged]
    merged.loc[stale, existing_features] = np.nan
    merged["satellite_status"] = np.select(
        [merged[existing_features].isna().all(axis=1), stale], ["missing", "stale"], default="fresh"
    ) if existing_features else "missing"
    return merged


def _merge_thresholds(panel: pd.DataFrame, thresholds: pd.DataFrame) -> pd.DataFrame:
    if thresholds.empty:
        panel["threshold_type"] = pd.NA
        panel["threshold_value_idr_per_kg"] = np.nan
        panel["threshold_exceeded"] = pd.NA
        return panel
    required = {"commodity_code", "market_level", "effective_start", "threshold_type", "threshold_value_idr_per_kg"}
    missing = required.difference(thresholds.columns)
    if missing:
        raise ValueError(f"Official-threshold file misses columns: {sorted(missing)}")
    right = thresholds.copy()
    right["effective_start"] = pd.to_datetime(right["effective_start"], errors="coerce")
    right["effective_end"] = pd.to_datetime(right.get("effective_end"), errors="coerce")
    merged = _groupwise_asof(
        panel, right, by=["commodity_code", "market_level"], left_on="date", right_on="effective_start", suffix="_threshold",
    )
    expired = merged["effective_end"].notna() & merged["date"].gt(merged["effective_end"])
    merged.loc[expired, ["threshold_type", "threshold_value_idr_per_kg"]] = pd.NA
    merged["threshold_exceeded"] = np.where(
        merged["price_idr_per_kg"].notna() & pd.to_numeric(merged["threshold_value_idr_per_kg"], errors="coerce").notna(),
        (merged["price_idr_per_kg"] > pd.to_numeric(merged["threshold_value_idr_per_kg"], errors="coerce")).astype("int8"),
        pd.NA,
    )
    return merged


def build_model_ready_dataset(
    prices: pd.DataFrame | str | Path,
    *,
    coverage_audit: pd.DataFrame | str | Path | None,
    weather: pd.DataFrame | str | Path | None,
    production: pd.DataFrame | str | Path | None,
    satellite: pd.DataFrame | str | Path | None,
    calendar: pd.DataFrame | str | Path | None,
    thresholds: pd.DataFrame | str | Path | None,
    start_date: str,
    end_date: str,
    bounded_price_ffill_days: int,
    satellite_max_carry_days: int,
    production_max_age_years: int,
    shock_threshold: float,
    output_all_base: str | Path,
    output_eligible_base: str | Path,
    metadata_path: str | Path,
    save_csv: bool = True,
    save_parquet: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Path], dict[str, Path]]:
    price_frame = _load_frame(prices)
    if price_frame.empty:
        raise ValueError("Price dataset is required as the anchor modality.")
    price_frame["province_code"] = price_frame["province_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
    panel = add_price_grid_and_features(
        price_frame,
        start_date=start_date,
        end_date=end_date,
        bounded_ffill_days=bounded_price_ffill_days,
        shock_threshold=shock_threshold,
    )
    panel["date"] = pd.to_datetime(panel["date"]).dt.normalize()

    calendar_frame = _load_frame(calendar)
    if not calendar_frame.empty:
        calendar_frame["date"] = pd.to_datetime(calendar_frame["date"], errors="coerce").dt.normalize()
        panel = panel.merge(calendar_frame, on="date", how="left", validate="many_to_one")

    weather_frame = _load_frame(weather)
    if not weather_frame.empty:
        weather_frame["date"] = pd.to_datetime(weather_frame["date"], errors="coerce").dt.normalize()
        weather_frame["province_code"] = weather_frame["province_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
        weather_frame = weather_frame.drop(columns=["province_name"], errors="ignore")
        panel = panel.merge(weather_frame, on=["province_code", "date"], how="left", validate="many_to_one")

    panel = _merge_production(panel, _load_frame(production), production_max_age_years)
    panel = _merge_satellite(panel, _load_frame(satellite), satellite_max_carry_days)
    panel = _merge_thresholds(panel, _load_frame(thresholds))

    audit = _load_frame(coverage_audit)
    audit_keys = ["province_code", "commodity_code", "market_level"]
    if not audit.empty:
        audit["province_code"] = audit["province_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
        audit_payload = audit[audit_keys + [column for column in ["coverage", "months_available", "eligible", "reason"] if column in audit]].drop_duplicates(audit_keys)
        panel = panel.merge(audit_payload, on=audit_keys, how="left", validate="many_to_one")
    else:
        panel["eligible"] = False
        panel["reason"] = "coverage_audit_missing"
    panel = panel.rename(columns={"eligible": "is_eligible_series", "reason": "eligibility_reason", "coverage": "price_series_coverage"})
    panel["is_eligible_series"] = panel["is_eligible_series"].fillna(False).astype(bool)

    weather_cols = [column for column in panel if column.startswith(("temperature_", "rainfall_", "soil_moisture_", "solar_radiation_"))]
    satellite_cols = [column for column in panel if column.startswith(("ndvi_", "ndwi_"))]
    calendar_cols = [column for column in panel if column.startswith("is_") and column not in {"is_eligible_series"}]
    panel["mask_price"] = panel["price_idr_per_kg"].notna().astype("int8")
    panel["mask_weather"] = panel[weather_cols].notna().any(axis=1).astype("int8") if weather_cols else 0
    panel["mask_production"] = panel["production_kg"].notna().astype("int8")
    panel["mask_satellite"] = panel[satellite_cols].notna().any(axis=1).astype("int8") if satellite_cols else 0
    panel["mask_calendar"] = panel[calendar_cols].notna().any(axis=1).astype("int8") if calendar_cols else 0
    panel["evidence_quality_score"] = (
        0.40 * panel["mask_price"]
        + 0.20 * panel["mask_weather"]
        + 0.15 * panel["mask_production"]
        + 0.15 * panel["mask_satellite"]
        + 0.10 * panel["mask_calendar"]
    )
    panel["evidence_status"] = np.select(
        [panel["mask_price"].eq(0), panel["evidence_quality_score"].lt(0.60)],
        ["insufficient_price", "insufficient_modalities"],
        default="sufficient",
    )
    panel["abstention_required"] = panel["evidence_status"].ne("sufficient")
    panel["data_version_date"] = pd.Timestamp.utcnow().isoformat()
    panel = panel.sort_values(["province_code", "commodity_code", "market_level", "date"]).reset_index(drop=True)
    eligible = panel[panel["is_eligible_series"]].copy()

    all_outputs = save_frame(panel, output_all_base, save_csv=save_csv, save_parquet=save_parquet)
    eligible_outputs = save_frame(eligible, output_eligible_base, save_csv=save_csv, save_parquet=save_parquet)
    metadata = {
        "unit_of_analysis": "province-commodity-market_level-day",
        "date_range": [str(panel["date"].min().date()), str(panel["date"].max().date())],
        "rows_all": len(panel),
        "rows_eligible": len(eligible),
        "series_all": int(panel["series_id"].nunique()),
        "series_eligible": int(eligible["series_id"].nunique()),
        "feature_columns": [column for column in panel.columns if column not in {"shock_7d", "threshold_exceeded", "price_t_plus_7", "price_t_plus_14"}],
        "label_columns": ["price_t_plus_7", "price_t_plus_14", "shock_7d", "threshold_exceeded"],
        "missingness_columns": ["mask_price", "mask_weather", "mask_production", "mask_satellite", "mask_calendar"],
    }
    save_json(metadata, metadata_path)
    return panel, eligible, all_outputs, eligible_outputs
