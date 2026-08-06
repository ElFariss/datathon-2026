# PasarPulse — Datathon RISTEK UI 2026

PasarPulse is an uncertainty-aware early-warning system for high-value horticultural commodity prices.

## Main notebook

- `notebooks/PasarPulse_A100_Research_Notebook.ipynb`

The notebook is executed and follows the requested research structure from title page through references. It presents validated outputs from the completed NVIDIA A100 architecture search.

## Experiment summary

- 120 architecture configurations screened
- 7 chronological rolling forecast origins
- 7-day and 14-day horizons
- commodities: Bawang Merah, Cabai Merah Keriting, Cabai Rawit Merah
- market levels: producer, wholesale, retail

## Validated headline results

| Model | Horizon | MAE | WAPE |
|---|---:|---:|---:|
| LightGBM log-ratio | 7 days | Rp3,275.46/kg | — |
| CatBoost commodity × market specialist | 7 days | Rp3,371.66/kg | 7.27% |
| CatBoost commodity × market specialist | 14 days | Rp4,858.38/kg | 10.44% |
| Best late-origin ensemble | 7 days | Rp3,642.35/kg | — |
| Best late-origin ensemble | 14 days | Rp5,004.57/kg | — |

## Scope

The 120-model sweep ran as GPU Python jobs on an NVIDIA A100. The notebook is the executed research and reporting layer; it does not falsely claim to retrain every configuration interactively.
