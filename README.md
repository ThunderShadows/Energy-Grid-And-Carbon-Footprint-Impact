# Energy Grid Carbon Impact ETL

A small ETL pipeline that pulls carbon intensity and generation-mix data for
the England region from the [Carbon Intensity API](https://carbonintensity.org.uk/)
and loads it into a BigQuery table. It runs automatically once a day via
GitHub Actions.

## How it works

`carbon_impact_etl.py` runs three steps:

1. **Extract** — calls `GET /regional/regionid/15` on the Carbon Intensity
   API to fetch the latest grid data for England.
2. **Transform** — parses the response into a flat record containing the
   forecast intensity (gCO2/kWh), intensity index, generation mix
   percentages (solar, wind, coal, gas, nuclear), and a timestamp.
3. **Load** — appends the record as a row to the BigQuery table
   `carbon-monitor-pipeline.carbon_data.grid_metrics`.

## Tools & requirements

| Tool | Purpose |
|---|---|
| Python 3.12 | Runtime |
| [`requests`](https://pypi.org/project/requests/) | HTTP calls to the Carbon Intensity API |
| [`google-cloud-bigquery`](https://pypi.org/project/google-cloud-bigquery/) | Loading rows into BigQuery |
| `pyarrow`, `numpy` | BigQuery client dependencies |
| Google Cloud BigQuery | Destination data warehouse |
| GitHub Actions | Daily scheduled execution |

Exact pinned versions are in [`requirements.txt`](requirements.txt).

## Setup

1. **Clone the repo and install dependencies**

   ```bash
   git clone <repo-url>
   cd energy_grid
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Set up a Google Cloud service account**

   - Create (or reuse) a GCP project containing the BigQuery dataset
     `carbon_data` with a table named `grid_metrics`.
   - Create a service account with permission to load data into that
     table (e.g. `roles/bigquery.dataEditor` + `roles/bigquery.jobUser`).
   - Download its JSON key.

3. **Authenticate locally** (for manual runs)

   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
   ```

4. **Run the pipeline manually**

   ```bash
   python carbon_impact_etl.py
   ```

   On success it prints `Successfully loaded rows to BigQuery.`

## Automated daily run (GitHub Actions)

The workflow at [`.github/workflows/daily_pipeline.yml`](.github/workflows/daily_pipeline.yml)
runs the pipeline automatically:

- **Schedule:** daily at `00:04 UTC` (cron `4 0 * * *`), plus manual
  triggering via `workflow_dispatch`.
- **Steps:** checks out the repo, sets up Python 3.12, installs
  dependencies from `requirements.txt`, authenticates to Google Cloud
  using `google-github-actions/auth@v2`, and runs
  `python carbon_impact_etl.py`.

To enable it on your own fork/repo:

1. Add a repository secret named **`GCP_SA_KEY`** containing the full
   contents of your service account JSON key
   (Settings → Secrets and variables → Actions → New repository secret).
2. Confirm Actions are enabled for the repository.
3. Trigger the workflow manually the first time via the **Actions** tab
   → "Daily Grid Carbon Monitoring ETL Pipeline" → **Run workflow**, to
   verify credentials and BigQuery access before waiting for the next
   scheduled run.

## Project structure

```
.
├── carbon_impact_etl.py            # Extract / transform / load pipeline
├── requirements.txt                # Python dependencies
└── .github/workflows/
    └── daily_pipeline.yml          # Daily GitHub Actions schedule
```
