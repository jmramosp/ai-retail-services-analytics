# Deployment and verification

## Local smoke test and demo

Run from the root of the repository with Python 3.12. Bind local launches to loopback:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open the URL printed by Streamlit, then sign off Home, **Use sample data**, Executive Dashboard and Data Quality. For a smoke endpoint, GET `/_stcore/health` on that local address. On Linux, use `python3.12 -m venv .venv` and `.venv/bin/python` in the same commands.

## Streamlit Community Cloud

The public [v1.0.0 release](https://github.com/jmramosp/ai-retail-services-analytics/releases/tag/v1.0.0) is available on GitHub. The owner supplied the [hosted demo URL](https://retail-services-analytics.streamlit.app/) and authorized use of the bundled demo assets. See the [redistribution review](SECURITY-REVIEW.md#redistribution-review).

The post-release browser check uploaded a two-row synthetic CSV, opened the Executive Dashboard automatically, verified the country filter, and opened Data Quality, Data Dictionary, Data Lineage, Data Explorer and Generic Data Upload from Advanced Settings.

For an authorized redeployment:

1. Grant the Streamlit GitHub integration only the repository access needed.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), choose **Create app** and select **jmramosp/ai-retail-services-analytics**, branch **main**, entry point **app.py**.
3. In **Advanced settings**, choose **Python 3.12**. The app needs no secrets, tokens, API keys or runtime environment variables. Keep the public-demo warning visible on both upload pages.
4. Only after explicit deployment approval, select **Deploy**. Check build logs, test the synthetic sample in a fresh session, verify filters and quality, and confirm the warning before sharing the URL.

Community Cloud picks up the root `requirements.txt`. Streamlit and Plotly are pinned there with Pandas, NumPy and openpyxl. The legacy dashboard requirements file delegates to the same runtime list. The repository paths used by the app resolve relative to the project. Python 3.12 and the local server were exercised on Windows. Review the Community Cloud build logs and quotas separately when changing the deployment.

The app caps uploads at 20 MiB per file, 40 MiB per batch and 100 MiB for expanded XLSX. Processing uses memory plus per-run temporary storage. Files are removed by normal temporary-directory cleanup and session results remain independent. These caps are not a capacity guarantee. Encourage synthetic or anonymized test files. The app does not execute uploaded macros or formulas and has no production authentication or remote data storage. Detailed exports require care with real datasets.

[Cloud deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Dependency discovery](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)

## Automated Linux validation

GitHub Actions runs on Ubuntu with Python 3.12. It installs requirements-dev.txt, runs pip check and pytest, then launches Streamlit on loopback and checks the health endpoint. Check the relevant GitHub Actions run for the result. This smoke check is separate from the local Windows browser verification and from a real Community Cloud deployment. Runtime paths use repository-relative paths or temporary directories. The workflow does not deploy or require secrets.
