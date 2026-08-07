"""ERA5-Land monthly download and province-day aggregation."""
from __future__ import annotations

import calendar
from pathlib import Path

import cdsapi
import geopandas as gpd
import numpy as np
import pandas as pd
import regionmask
import xarray as xr

from ..credentials import load_project_credentials
from ..utils import save_frame

DEFAULT_VARIABLES = [
    "2m_temperature",
    "total_precipitation",
    "volumetric_soil_water_layer_1",
    "surface_solar_radiation_downwards",
]


def build_cds_client(project_root: str | Path) -> cdsapi.Client:
    settings = load_project_credentials(required=("CDS_API_KEY",), project_root=project_root)
    return cdsapi.Client(
        url=settings.get("CDS_API_URL") or "https://cds.climate.copernicus.eu/api",
        key=settings["CDS_API_KEY"],
    )


def month_range(start_date: str, end_date: str) -> list[pd.Period]:
    return list(pd.period_range(pd.Timestamp(start_date).to_period("M"), pd.Timestamp(end_date).to_period("M"), freq="M"))


def download_era5_month(
    period: pd.Period,
    *,
    output_dir: str | Path,
    area: list[float],
    variables: list[str],
    project_root: str | Path,
    overwrite: bool = False,
) -> Path:
    output = Path(output_dir) / f"era5_land_{period.year}_{period.month:02d}.nc"
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and output.stat().st_size > 0 and not overwrite:
        return output
    days = [f"{day:02d}" for day in range(1, calendar.monthrange(period.year, period.month)[1] + 1)]
    request = {
        "variable": variables,
        "year": str(period.year),
        "month": f"{period.month:02d}",
        "day": days,
        "time": [f"{hour:02d}:00" for hour in range(24)],
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": [float(value) for value in area],
    }
    build_cds_client(project_root).retrieve("reanalysis-era5-land", request, str(output))
    return output


def download_era5_range(
    start_date: str,
    end_date: str,
    *,
    output_dir: str | Path,
    area: list[float],
    variables: list[str] | None,
    project_root: str | Path,
    overwrite: bool = False,
) -> list[Path]:
    return [
        download_era5_month(
            period,
            output_dir=output_dir,
            area=area,
            variables=variables or DEFAULT_VARIABLES,
            project_root=project_root,
            overwrite=overwrite,
        )
        for period in month_range(start_date, end_date)
    ]


def _normalize_dimensions(dataset: xr.Dataset) -> xr.Dataset:
    rename: dict[str, str] = {}
    if "valid_time" in dataset.dims or "valid_time" in dataset.coords:
        rename["valid_time"] = "time"
    if "latitude" in dataset.dims or "latitude" in dataset.coords:
        rename["latitude"] = "lat"
    if "longitude" in dataset.dims or "longitude" in dataset.coords:
        rename["longitude"] = "lon"
    if rename:
        dataset = dataset.rename(rename)
    if "expver" in dataset.dims:
        dataset = dataset.max("expver", skipna=True)
    if float(dataset.lat.values[0]) > float(dataset.lat.values[-1]):
        dataset = dataset.sortby("lat")
    return dataset


def _find_var(dataset: xr.Dataset, candidates: list[str]) -> xr.DataArray:
    for name in candidates:
        if name in dataset:
            return dataset[name]
    raise KeyError(f"Variables {candidates} unavailable. Found: {list(dataset.data_vars)}")


def daily_weather_dataset(dataset: xr.Dataset) -> xr.Dataset:
    ds = _normalize_dimensions(dataset)
    temperature = _find_var(ds, ["t2m", "2m_temperature"])
    precipitation = _find_var(ds, ["tp", "total_precipitation"])
    soil = _find_var(ds, ["swvl1", "volumetric_soil_water_layer_1"])
    radiation = _find_var(ds, ["ssrd", "surface_solar_radiation_downwards"])
    return xr.Dataset(
        {
            "temperature_c_mean": temperature.resample(time="1D").mean() - 273.15,
            "temperature_c_min": temperature.resample(time="1D").min() - 273.15,
            "temperature_c_max": temperature.resample(time="1D").max() - 273.15,
            "rainfall_mm_sum": precipitation.resample(time="1D").sum() * 1000.0,
            "soil_moisture_layer1_mean": soil.resample(time="1D").mean(),
            "solar_radiation_mj_m2_sum": radiation.resample(time="1D").sum() / 1_000_000.0,
        }
    )


def aggregate_era5_to_provinces(
    netcdf_paths: list[str | Path],
    *,
    provinces_path: str | Path,
    province_code_col: str,
    province_name_col: str,
    output_base: str | Path,
    save_csv: bool = True,
    save_parquet: bool = True,
) -> tuple[pd.DataFrame, dict[str, Path]]:
    provinces = gpd.read_file(provinces_path).to_crs(4326).reset_index(drop=True)
    required = {province_code_col, province_name_col}
    missing = required.difference(provinces.columns)
    if missing:
        raise ValueError(f"Province boundary file misses columns: {sorted(missing)}")
    provinces[province_code_col] = provinces[province_code_col].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)

    masks = None
    weights = None
    rows: list[pd.DataFrame] = []
    for path in sorted(map(Path, netcdf_paths)):
        with xr.open_dataset(path) as raw:
            daily = daily_weather_dataset(raw).load()
        if masks is None:
            masks = regionmask.mask_3D_geopandas(provinces, daily.lon, daily.lat)
            weights = np.cos(np.deg2rad(daily.lat))
        month_frame: pd.DataFrame | None = None
        for variable in daily.data_vars:
            data = daily[variable]
            numerator = (data * masks * weights).sum(dim=("lat", "lon"), skipna=True)
            denominator = (masks * weights).where(data.notnull()).sum(dim=("lat", "lon"), skipna=True)
            regional = (numerator / denominator).to_dataframe(name=variable).reset_index()
            month_frame = regional if month_frame is None else month_frame.merge(regional, on=["time", "region"], how="outer")
        assert month_frame is not None
        month_frame["province_code"] = month_frame["region"].map(lambda i: str(provinces.iloc[int(i)][province_code_col]).zfill(2))
        month_frame["province_name"] = month_frame["region"].map(lambda i: str(provinces.iloc[int(i)][province_name_col]))
        month_frame = month_frame.rename(columns={"time": "date"}).drop(columns=["region"])
        month_frame["weather_grid_coverage"] = month_frame[[
            "temperature_c_mean", "rainfall_mm_sum", "soil_moisture_layer1_mean", "solar_radiation_mj_m2_sum"
        ]].notna().mean(axis=1)
        rows.append(month_frame)

    result = pd.concat(rows, ignore_index=True).sort_values(["province_code", "date"]).reset_index(drop=True)
    result["date"] = pd.to_datetime(result["date"]).dt.normalize()
    result["weather_status"] = np.where(result["weather_grid_coverage"].ge(0.75), "ok", "partial")
    outputs = save_frame(result, output_base, save_csv=save_csv, save_parquet=save_parquet)
    return result, outputs
