# SkyLens deployment

The public deployment uses one Render Free instance in Singapore. It first went live on 30 November 2026 from source revision `00f23cc0879815a72e5f673ff06cc7004327c315`. [Flights](https://skylens-indian-airfare.onrender.com/) · [Health](https://skylens-indian-airfare.onrender.com/health) · [API documentation](https://skylens-indian-airfare.onrender.com/docs) · [Research](https://skylens-indian-airfare.onrender.com/research.html)

## Runtime

One Python web service builds and serves the Vite app and hosts FastAPI on the same HTTPS origin. Render's native Python runtime includes Node and npm. The Blueprint defaults to one free service in Singapore with Python 3.12.14, Node 24.11.1 and readiness checks on `/health`. [Render runtimes](https://render.com/docs/native-runtimes) · [Blueprint reference](https://render.com/docs/blueprint-spec)

| Setting | Value |
| --- | --- |
| Build | `bash scripts/render.sh build` |
| Start | `bash scripts/render.sh start` |
| Health | `/health` must return 200 with `cabin_2023` and `network_2020` |
| Port | The host provides `PORT`. Default 10000. |
| Browser origin | `SKYLENS_CORS_ORIGINS` defaults to empty when using the host launcher. Supply explicit origins only for a separate frontend. |
| Market source | `SKYLENS_KIWI_FARES_ENABLED=false` disables provider lookups. The normal keyless integration requires outbound HTTPS. |
| Local smoke check | `SKYLENS_BIND_HOST=127.0.0.1` keeps the host launcher on loopback during local checks. |

## Build source and model files

Use the existing public repository as the canonical source. Prepare the hosting build from a separate **private** snapshot of the validated public commit with exactly two additional native model files.

- `models/cabin_2023/model.cbm`
- `models/network_2020/model.cbm`

Restore the files from an authorized archive with `python scripts/restore_runtime_models.py --from-directory <archive-root>`. The script compares each binary with its pinned digest in `models/<cohort>/metadata.json`. Run `python scripts/restore_runtime_models.py` in the build source to verify them in place. Both build and start check the digests. The build uses the checked-in reviewed metadata and summary tables. Raw and processed training data, unpublished predictions, evidence, checkpoints, credentials and local logs stay out of the build source. [Dataset and model restoration](INSTALLATION.md#source-only-research-reconstruction)

Deploy the Blueprint from the private build repository. Render reads its `main` branch and rebuilds when it receives a commit.

## Updating the live service

1. Test the next public source revision, run the repository guard, and push it to the public repository.
2. In an authorized checkout of the private build repository, fetch the tested revision from the public repository and merge it into the private `main` branch. Preserve the two frozen model files and record the source revision in the merge message.
3. Run `python scripts/restore_runtime_models.py` to verify the two hashes. Review the private diff and confirm that the only extra tracked payload remains the two model binaries.
4. Push private `main` normally. Watch the Render deploy logs and repeat the HTTPS health, fare search and research inference checks. Documentation-only changes can stay on the public repository.

## Budget and readiness

Verify the workspace has no payment method before provisioning the free service. Render suspends its free services or pauses builds at included limits in an account without one. Free instances sleep after 15 minutes of inactivity and may take around a minute to start. Sustained provider traffic can also lead to limits. [Render free-service terms](https://render.com/docs/free)

The Hobby workspace showed no payment method and $0.00 USD in charges after verification.

## Production verification

| Check | Observed on 30 November 2026 |
| --- | --- |
| Build and readiness | Render completed the Linux build and loaded both checksummed CatBoost artifacts. `/health` returned HTTP 200. |
| Desktop flight search | DEL → BOM for one traveller on 12 December returned ₹8,251–₹8,720 from 15 comparable itineraries. |
| Mobile flight search | At 390 px, DEL → IXC for two Economy travellers on IndiGo on 13 December returned a ₹14,551.50 whole-party median from two itineraries. The UI omitted the range for the limited sample. |
| Mobile controls and navigation | Trip type, airport autocomplete and swap, traveller count, carrier selection and footer links worked without horizontal page overflow. |
| Research and coverage | The live browser rendered a native CatBoost research result, its SHAP explanation in unverified model-output units, and the historical route evidence table. Both inference requests returned HTTP 200. |
| Public API | Swagger UI, OpenAPI, the quote CSV and schema, and the airport directory responded over HTTPS. An exact-date search returned an INR total for two travellers. Same-airport and past-date searches and an invalid research profile returned HTTP 422. |
| Browser diagnostics | The checked Flights and Research paths showed no browser console warnings or errors. The monitored fare and research requests succeeded. |

The fare examples are point-in-time market observations. Actual booking prices and source availability vary. Historical model outputs have an unverified target, and customer-facing ML fare prediction remains disabled.
