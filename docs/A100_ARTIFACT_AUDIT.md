# A100 artifact audit

This audit was executed through the existing JupyterHub kernel API on 2026-08-09.
The remote session reported:

```text
workspace: /home/nafisnaufal1426/adit/datathon-semi/pasarpulse_data_pipeline_v6
user: nafisnaufal1426
GPU: NVIDIA A100-SXM4-80GB
```

No credentials are stored in this document.

## Methodology source

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `PasarPulse_MM_AI_Product_Concept_Paper.docx` | 123,913 | `9a5ced7d9aff7c93aa9818c941850a14f627db5c1c8080798d08c5a11e7752ed` |

The extracted methodology is transcribed in [METHODOLOGY.md](METHODOLOGY.md).

## Remote source-data audit

| Artifact | Rows | Coverage / status | SHA-256 |
|---|---:|---|---|
| `data/processed/price_daily.csv` | 181,177 | 2024-02-01 to 2026-07-31; 34 provinces; BM/CMK/CRM; producer/wholesale/retail | `5852923c64029214352b99cd8c292d12ad8df0549e98609871004d2c5f3cc4dc` |
| `data/processed/production_annual.csv` | 342 | 38 provinces; BM/CMK/CRM; annual structural context | `b22ff7d7e47ef1a0daf248c097b42af92743d364e59e699a420646b5a7a11328` |
| `data/manual/calendar_events.csv` | 131 | Official calendar events | `9b02a2da80ade00f755205bb14bc9b0f8c4af12fd43cae00c864c6733dbff709` |
| `data/reference/indonesia_provinces.geojson` | 38 features | Canonical province geometry | `f8e158195cfd5e3ac28b254ed1c1cb79987a832b82e1605b5559cd3b5351e94e` |

The remote workspace did not contain `data/reference/satellite_zones.geojson`.
Satellite remains a proposal modality and is not treated as an implemented
input to the winning replay artifact.

## Remote model-output audit

| Artifact | SHA-256 |
|---|---|
| `proposed_model_run/results/oof_predictions.csv` | `735f7c71886633e164153c93f0d87bc8550ef17656348336b901c710d6050855` |
| `proposed_model_run/results/pooled_metrics.csv` | `7496a5a4ab8be5a94449a2746d902c9f3ccf72c70d749c404f5129c88247e116` |
| `proposed_gpu_v2/results/oof_predictions.csv` | `2738977a88344127d88c60a8399daf0c2a583dec6fe995ee2d44ad936fad8757` |
| `proposed_gpu_run/results/oof_predictions.csv` | `0be07e918d527dfa0810fdb7f4b739ddbf82b06f0d4f169ecac3f32eaf2b51db` |
| `architecture_sweep_50/results/evaluations.csv` | `c43f62938506c03fb5d8cfdc8e95b61e7237ce92151931b636a19ec229f0476c` |
| `best_model_weights/expert_lgb_logratio_7d.txt` | `5262e0bd101a88628955b846bbd9452aa2284de65d30ca7d80f0439b95702fc5` |
| `best_model_weights/expert_lgb_logratio_14d.txt` | `b84b4904fccd38dfa559afca75ab6ac392b5133143e72f8459e11b9f2939b0e8` |

These hashes match the corresponding committed local archive files.

## Price-file discrepancy resolution

The remote and local `price_daily.csv` files have the same size and all
semantic coverage checks, but their raw hashes differ because
`extraction_timestamp` is generated when the normalized snapshot is written.
The remote first-row timestamp was `2026-08-04T09:56:19.008693+00:00`; the
local archive was written at `2026-08-04T09:53:25.916174+00:00`.

After replacing only that run-generated column with an empty value, both files
produce this canonical SHA-256:

```text
9bc2069453efd96dfd7ddab4fb72f8af135a1e5235e5866ef31a576673d3066b
```

Therefore the difference is provenance timestamp metadata, not a price,
identifier, date, market-level, commodity, or revision-content discrepancy.
