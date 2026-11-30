# SkyLens deployment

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

Deploy the Blueprint from the private snapshot only. Connect the host to that repository with repository-scoped access. Updates should use a new snapshot of a tested public commit with the same artifact integrity checks. A snapshot commit can trigger a host rebuild. Keep the public source revision in the private snapshot commit message.

## Budget and readiness

Verify the workspace has no payment method before provisioning the free service. Render suspends its free services or pauses builds at included limits in an account without one. Free instances sleep after 15 minutes of inactivity and may take around a minute to start. Sustained provider traffic can also lead to limits. [Render free-service terms](https://render.com/docs/free)

Before listing a live URL, verify HTTPS, `/health`, both HTML pages, the logo and compiled assets, airport search, an actual market estimate, an invalid search, native research and SHAP, and desktop and mobile browser behavior. The health endpoint confirms local artifact loading. Provider availability depends on real market lookups and receives a separate check. Refresh this page and the README with the verified URL and observed limitations after deployment.
