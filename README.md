# SkyLens · Indian Airfare Intelligence

SkyLens searches Indian domestic itineraries and estimates an indicative INR total for the travelling party. A separate research workspace reproduces historical CatBoost results and explains how features influence them.

![SkyLens flight search and market fare result for New Delhi to Mumbai](docs/screenshots/flights-fare-estimate.jpg)

*Actual local build on 30 November 2026. The estimate is based on a dated provider sample, with tax and fee inclusion unknown.*
  
## Features

- Search the reviewed directory of 165 Indian IATA codes by city, airport name or code.
- Select one-way or return dates, travellers, cabin and an optional domestic airline.
- See an indicative whole-party fare and its sample size. SkyLens compares exact itineraries, separates stop patterns, and counts a distinct itinerary once.
- Inspect historical route coverage, saved evaluations, native SHAP explanations and the quote-intake schema at [/research.html](http://127.0.0.1:8000/research.html) when running locally.

## Architecture and stack

React, TypeScript and Vite power the frontend. FastAPI and Uvicorn serve the built pages, static assets and same-origin JSON API. Python, pandas and CatBoost support the historical research. Native CatBoost SHAP explains individual research outputs.

```mermaid
flowchart LR
    UI[React Flights and Research] --> API[FastAPI]
    API --> Directory[Airport and route metadata]
    API --> Market[Kiwi market observations]
    Market --> Stats[Comparable-itinerary median and quartiles]
    API --> Models[Frozen research CatBoost models]
    Models --> SHAP[Native SHAP explanations]
```

Key entry points include `GET /health`, `GET /flights/airports`, `POST /flights/estimate`, `POST /research/predict` and `POST /research/explain`. The running backend serves interactive OpenAPI docs at [/docs](http://127.0.0.1:8000/docs). [API guide](docs/API_GUIDE.md)

## Data and model methodology

The historical cohorts are evaluated separately. Cabin research uses a 2023 source with Economy, Premium Economy and Business labels. The broader 2020 Network cohort uses an unspecified cabin label. The frozen training pipeline validates features, separates quote groups across chronological splits and records holdout errors. Airport metadata comes from OurAirports. [Dataset registry](data/metadata/dataset_registry.json) · [Provenance and license notes](reports/dataset_licensing_and_provenance.md) · [Model evaluation](reports/project_qa_audit_20261129.md#c-prediction-validation)

Customer-facing estimates use comparable market observations. For fewer than eight usable itineraries, SkyLens shows a limited-sample median. Larger samples also show the middle half of the observed prices. The current models have unverified target currency and scope, and neither holdout covers the current research serving domain. Research outputs use source units. Independent checkout-price error remains unmeasured. [Estimator and accuracy report](reports/market_accuracy_evaluation.md)

## Project layout

| Location | Contents |
| --- | --- |
| `frontend/` | React pages, styles and client tests |
| `backend/app/` | FastAPI, source integration, validation and inference |
| `src/skylens/` | Data preparation, training, evaluation and quote tooling |
| `models/` | Frozen model metadata, support and feature summaries |
| `data/metadata/` | Registry, source definitions and preservation hashes |
| `scripts/` | Artifact restoration, local checks and host entry points |
| `tests/`, `docs/` and `reports/` | Regression tests, instructions and audit evidence |

## Install and run

Use Python 3.12, Node.js 22 or newer, Git, and [uv](https://docs.astral.sh/uv/). The Python dependencies are pinned in `requirements.txt`. The frontend uses `frontend/package-lock.json`.

```powershell
git clone https://github.com/SachitBabbar07/skylens-indian-airfare-intelligence.git
Set-Location skylens-indian-airfare-intelligence
.\setup.ps1
.\run.ps1
```

[Open Flights](http://127.0.0.1:8000/) · [API health](http://127.0.0.1:8000/health)

A source-only clone includes the Flights interface, airport directory, fare integration and research evidence. Restore the two original binaries from an authorized local archive to enable native inference and obtain a healthy model readiness check. The restore command checks SHA-256 and preserves existing model files.

```powershell
.\.venv\Scripts\python.exe scripts/restore_runtime_models.py --from-directory 'C:\path\to\authorized-archive'
```

The archive root must contain `models/cabin_2023/model.cbm` and `models/network_2020/model.cbm`. Raw datasets and private quote evidence remain local. [Installation and artifact restoration](docs/INSTALLATION.md)

## Verify changes

Run `npm --prefix frontend test` and `npm --prefix frontend run build`. With the preserved datasets, binaries and checkpoints, run `.\.venv\Scripts\python.exe -m pytest -q`. Source-only checkouts can run the [portable test suite](docs/INSTALLATION.md#portable-checks). [QA evidence](reports/project_qa_audit_20261129.md)

## Deployment

SkyLens is live on a single Render Free web service in Singapore. Vite and FastAPI share one HTTPS origin. The private build source contains the checksummed model binaries and tracks the deployed public source revision. The first request after the instance sleeps can take around a minute. [Deployment configuration and production verification](docs/DEPLOYMENT.md) · [Render free-service limits](https://render.com/docs/free)

| Live service | Link |
| --- | --- |
| Flight search | [Open SkyLens](https://skylens-indian-airfare.onrender.com/) |
| Backend readiness | [FastAPI health](https://skylens-indian-airfare.onrender.com/health) |
| API reference | [Swagger UI](https://skylens-indian-airfare.onrender.com/docs) · [OpenAPI JSON](https://skylens-indian-airfare.onrender.com/openapi.json) |
| Historical analysis | [Research Mode](https://skylens-indian-airfare.onrender.com/research.html) |

SkyLens source and original documentation are [MIT licensed](LICENSE). Third-party data and artifacts retain their source terms.
