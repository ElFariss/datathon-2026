"""Sentinel-2 L2A discovery and vegetation-anomaly feature extraction."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from pystac_client import Client
from rasterio.enums import Resampling
from rasterio.mask import mask
from rasterio.warp import reproject, transform_geom
from tqdm.auto import tqdm

from ..credentials import load_project_credentials
from ..utils import save_frame

DEFAULT_STAC_URL = "https://stac.dataspace.copernicus.eu/v1/"


def _choose_asset(assets: dict[str, Any], candidates: list[str]) -> str | None:
    lowered = {key.casefold(): value for key, value in assets.items()}
    for candidate in candidates:
        asset = assets.get(candidate) or lowered.get(candidate.casefold())
        if asset:
            href = asset.get("href") if isinstance(asset, dict) else getattr(asset, "href", None)
            if href:
                return str(href)
    return None


def search_sentinel2(
    zones_path: str | Path,
    *,
    zone_code_col: str,
    zone_name_col: str,
    start_date: str,
    end_date: str,
    max_cloud: float,
    period_days: int,
    output_base: str | Path,
    stac_url: str = DEFAULT_STAC_URL,
    collection: str = "sentinel-2-l2a",
    save_csv: bool = True,
    save_parquet: bool = True,
) -> tuple[pd.DataFrame, dict[str, Path]]:
    zones = gpd.read_file(zones_path).to_crs(4326)
    missing = {zone_code_col, zone_name_col}.difference(zones.columns)
    if missing:
        raise ValueError(f"Satellite zone file misses columns: {sorted(missing)}")
    catalog = Client.open(stac_url)
    catalog.add_conforms_to("ITEM_SEARCH")
    rows: list[dict[str, Any]] = []
    for _, zone in tqdm(zones.iterrows(), total=len(zones), desc="STAC zones"):
        search = catalog.search(
            collections=[collection],
            datetime=f"{start_date}/{end_date}",
            intersects=zone.geometry.__geo_interface__,
            query={"eo:cloud_cover": {"lte": float(max_cloud)}},
            max_items=None,
        )
        for item in search.items():
            assets = {key: value.to_dict() for key, value in item.assets.items()}
            rows.append(
                {
                    "zone_code": str(zone[zone_code_col]),
                    "zone_name": str(zone[zone_name_col]),
                    "item_id": item.id,
                    "datetime": item.properties.get("datetime"),
                    "cloud_cover": item.properties.get("eo:cloud_cover"),
                    "grid_code": item.properties.get("grid:code"),
                    "platform": item.properties.get("platform"),
                    "red_uri": _choose_asset(assets, ["B04_10m", "B04", "red", "red-jp2"]),
                    "nir_uri": _choose_asset(assets, ["B08_10m", "B08", "nir", "nir08", "nir-jp2"]),
                    "green_uri": _choose_asset(assets, ["B03_10m", "B03", "green", "green-jp2"]),
                    "scl_uri": _choose_asset(assets, ["SCL_20m", "SCL", "scl", "classification"]),
                    "product_uri": _choose_asset(assets, ["Product", "product", "visual"]),
                }
            )
    frame = pd.DataFrame(rows)
    if not frame.empty:
        frame["datetime"] = pd.to_datetime(frame["datetime"], utc=True, errors="coerce")
        origin = pd.Timestamp(start_date, tz="UTC")
        frame["period_index"] = ((frame["datetime"] - origin).dt.days // int(period_days)).astype("Int64")
        frame["period_start"] = origin + pd.to_timedelta(frame["period_index"] * int(period_days), unit="D")
        frame = (
            frame.sort_values(["zone_code", "period_start", "cloud_cover", "datetime"])
            .drop_duplicates(["zone_code", "period_start"], keep="first")
            .reset_index(drop=True)
        )
    outputs = save_frame(frame, output_base, save_csv=save_csv, save_parquet=save_parquet)
    return frame, outputs


def configure_cdse_s3(project_root: str | Path) -> dict[str, str]:
    settings = load_project_credentials(
        required=("CDSE_S3_ACCESS_KEY", "CDSE_S3_SECRET_KEY"),
        project_root=project_root,
    )
    endpoint = (settings.get("CDSE_S3_ENDPOINT") or "https://eodata.dataspace.copernicus.eu").rstrip("/")
    endpoint_host = endpoint.removeprefix("https://").removeprefix("http://")
    os.environ.update(
        {
            "AWS_S3_ENDPOINT": endpoint_host,
            "AWS_ENDPOINT_URL": endpoint,
            "AWS_ACCESS_KEY_ID": settings["CDSE_S3_ACCESS_KEY"],
            "AWS_SECRET_ACCESS_KEY": settings["CDSE_S3_SECRET_KEY"],
            "AWS_HTTPS": "YES",
            "AWS_VIRTUAL_HOSTING": "FALSE",
            "AWS_DEFAULT_REGION": "default",
            "GDAL_HTTP_TCP_KEEPALIVE": "YES",
            "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
        }
    )
    return settings


def _raster_uri(uri: str) -> str:
    if uri.startswith("s3://"):
        return "/vsis3/" + uri.removeprefix("s3://")
    if uri.startswith("https://") or uri.startswith("http://"):
        return "/vsicurl/" + uri
    return uri


def _read_masked_band(uri: str, geometry_4326: dict) -> tuple[np.ndarray, dict[str, Any]]:
    with rasterio.open(_raster_uri(uri)) as src:
        geometry = transform_geom("EPSG:4326", src.crs, geometry_4326)
        array, transform = mask(src, [geometry], crop=True, filled=False)
        band = array[0].astype("float32").filled(np.nan)
        return band, {
            "transform": transform,
            "crs": src.crs,
            "height": band.shape[0],
            "width": band.shape[1],
        }


def _compute_indices(
    red_uri: str,
    nir_uri: str,
    green_uri: str | None,
    scl_uri: str,
    geometry_4326: dict,
    valid_scl_classes: set[int],
) -> dict[str, float]:
    red, profile = _read_masked_band(red_uri, geometry_4326)
    nir, _ = _read_masked_band(nir_uri, geometry_4326)
    scl, scl_profile = _read_masked_band(scl_uri, geometry_4326)
    green = None
    if green_uri:
        green, green_profile = _read_masked_band(green_uri, geometry_4326)
        if green.shape != red.shape or green_profile["transform"] != profile["transform"]:
            aligned_green = np.empty(red.shape, dtype="float32")
            reproject(
                source=green,
                destination=aligned_green,
                src_transform=green_profile["transform"],
                src_crs=green_profile["crs"],
                dst_transform=profile["transform"],
                dst_crs=profile["crs"],
                resampling=Resampling.bilinear,
            )
            green = aligned_green
    if scl.shape != red.shape or scl_profile["transform"] != profile["transform"]:
        aligned_scl = np.empty(red.shape, dtype="float32")
        reproject(
            source=scl,
            destination=aligned_scl,
            src_transform=scl_profile["transform"],
            src_crs=scl_profile["crs"],
            dst_transform=profile["transform"],
            dst_crs=profile["crs"],
            resampling=Resampling.nearest,
        )
        scl = aligned_scl

    scl_codes = np.where(np.isfinite(scl), scl, -9999).astype("int16")
    valid = np.isfinite(red) & np.isfinite(nir) & np.isin(scl_codes, list(valid_scl_classes))
    denominator = nir + red
    valid &= np.abs(denominator) > 1e-6
    ndvi = np.where(valid, (nir - red) / denominator, np.nan)
    ndwi = None
    if green is not None:
        ndwi_denominator = green + nir
        ndwi_valid = valid & np.isfinite(green) & (np.abs(ndwi_denominator) > 1e-6)
        ndwi = np.where(ndwi_valid, (green - nir) / ndwi_denominator, np.nan)

    valid_count, total_count = int(np.isfinite(ndvi).sum()), int(ndvi.size)
    if valid_count == 0:
        return {
            "ndvi_mean": np.nan, "ndvi_std": np.nan, "ndvi_p10": np.nan,
            "ndvi_p90": np.nan, "ndwi_mean": np.nan,
            "valid_pixel_fraction": 0.0,
        }
    return {
        "ndvi_mean": float(np.nanmean(ndvi)),
        "ndvi_std": float(np.nanstd(ndvi)),
        "ndvi_p10": float(np.nanpercentile(ndvi, 10)),
        "ndvi_p90": float(np.nanpercentile(ndvi, 90)),
        "ndwi_mean": float(np.nanmean(ndwi)) if ndwi is not None and np.isfinite(ndwi).any() else np.nan,
        "valid_pixel_fraction": valid_count / total_count,
    }


def extract_satellite_features(
    manifest: pd.DataFrame | str | Path,
    *,
    zones_path: str | Path,
    zone_code_col: str,
    output_base: str | Path,
    project_root: str | Path,
    valid_scl_classes: list[int] | set[int] = (4, 5),
    save_csv: bool = True,
    save_parquet: bool = True,
) -> tuple[pd.DataFrame, dict[str, Path]]:
    configure_cdse_s3(project_root)
    scenes = manifest.copy() if isinstance(manifest, pd.DataFrame) else (
        pd.read_parquet(manifest) if Path(manifest).suffix == ".parquet" else pd.read_csv(manifest)
    )
    zones = gpd.read_file(zones_path).to_crs(4326)
    if zone_code_col not in zones:
        raise ValueError(f"Zone file does not contain {zone_code_col}")
    zone_map = {str(row[zone_code_col]): row.geometry.__geo_interface__ for _, row in zones.iterrows()}
    rows: list[dict[str, Any]] = []
    valid_classes = set(map(int, valid_scl_classes))
    for record in tqdm(scenes.to_dict("records"), desc="Sentinel-2 features"):
        code = str(record["zone_code"])
        geometry = zone_map.get(code)
        if geometry is None:
            rows.append({**record, "status": "missing_zone_geometry"})
            continue
        required = [record.get("red_uri"), record.get("nir_uri"), record.get("scl_uri")]
        if any(pd.isna(value) or not value for value in required):
            rows.append({**record, "status": "missing_asset"})
            continue
        try:
            features = _compute_indices(
                str(record["red_uri"]), str(record["nir_uri"]),
                None if pd.isna(record.get("green_uri")) else str(record.get("green_uri")),
                str(record["scl_uri"]), geometry, valid_classes,
            )
            rows.append({**record, **features, "status": "ok"})
        except Exception as exc:
            rows.append({**record, "status": "error", "error": repr(exc)})

    frame = pd.DataFrame(rows)
    if not frame.empty:
        frame["datetime"] = pd.to_datetime(frame["datetime"], errors="coerce", utc=True)
        frame["date"] = frame["datetime"].dt.tz_convert(None).dt.normalize()
        frame["month"] = frame["datetime"].dt.month
        ok = frame["status"].eq("ok")
        baseline = frame.loc[ok].groupby(["zone_code", "month"])["ndvi_mean"].agg(["mean", "std"])
        frame = frame.join(baseline, on=["zone_code", "month"])
        frame["ndvi_anomaly"] = frame["ndvi_mean"] - frame["mean"]
        frame["ndvi_zscore"] = frame["ndvi_anomaly"] / frame["std"].replace(0, np.nan)
        frame = frame.rename(columns={"mean": "ndvi_monthly_baseline", "std": "ndvi_monthly_baseline_std"})
        frame["satellite_quality"] = np.select(
            [frame["status"].ne("ok"), frame["valid_pixel_fraction"].lt(0.25)],
            [frame["status"], "low_valid_pixels"],
            default="ok",
        )
    outputs = save_frame(frame, output_base, save_csv=save_csv, save_parquet=save_parquet)
    return frame, outputs
