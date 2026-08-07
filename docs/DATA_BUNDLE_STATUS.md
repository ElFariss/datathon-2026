# PasarPulse data bundle status

Target period: **2024-02-01 through 2026-07-31**.

## Included now

- The complete PasarPulse-MM v6 pipeline.
- PIHPS daily report snapshots for 2024-02-01 through 2026-07-31 across the three target commodities and three market levels.
- PIHPS snapshot, checksum, unit/revision, and province-mapping audits.
- Price-only rolling-origin baseline predictions and metrics for eligible series.
- Official calendar-event input table.
- Official price-threshold input table.
- Generated daily calendar features for the target period.
- A deterministic manifest for all **30 expected SP2KP monthly workbooks**.
- BPS source/year manifest for production and harvested area (2023–2025).
- Downloaded and validated BIG province boundaries and province-fallback satellite zones (38 features each).
- Downloaded BPS production and harvested-area source snapshots for 2023–2025, with raw HTML, selected CSV tables, merged panel, and acquisition manifest.
- A resumable one-command acquisition script and machine-readable status/checksum files.

## Availability caveats

The BPS panel contains 342 province × commodity × year rows across 2023–2025.
336 rows have both production and harvested-area values. Six source cells are
absent in the official tables and remain explicit `NaN` values rather than being
fabricated: Bali/Cabai Keriting (2023), Papua Pegunungan/Cabai Keriting (2023),
Kalimantan Utara/Bawang Merah (2024), and all three commodities for Papua
Pegunungan (2024).

`satellite_zones.geojson` is a province-level fallback for pipeline smoke tests;
it is not a producing-district cropland mask. The current graph implementation
also uses the boundary geometry for adjacency/kNN features; a later graph
variant can add explicit OSM/Geofabrik transport topology.

The raw PIHPS and SP2KP inputs remain included as before. ERA5-Land and Sentinel-2
are optional, credentialed inputs and are disabled in the supplied configuration.

Run this on an ordinary Linux machine, VM, or Colab runtime with internet access:

```bash
unzip pasarpulse_data_bundle_2024-02_to_2026-07.zip
cd pasarpulse_data_bundle_2024-02_to_2026-07
./download_all_data.sh
```

The downloader is resumable and writes:

- `data/acquisition/download_status.csv`
- `data/acquisition/download_status.json`
- `data/acquisition/SHA256SUMS.txt`

ERA5-Land and Sentinel-2 are optional and disabled in the supplied configuration. After credentials are configured, add `--include-optional`.
