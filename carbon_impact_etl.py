import os
import json
import requests
from datetime import datetime, timezone
from google.cloud import bigquery

API_URL = "https://api.carbonintensity.org.uk/regional/regionid/15"

def extract_grid_data():
    response = requests.get(API_URL, headers={"Accept": "application/json"})
    if response.status_code != 200:
        raise Exception(f"API Error: Status {response.status_code}")
    return response.json()

def transform_data(raw_json):
    root_data = raw_json["data"][0]
    from_time = root_data["from"]
    to_time = root_data["to"]

    region_data = root_data["regions"][0]
    region_name = region_data["shortname"]

    intensity_forecast = region_data["intensity"]["forecast"]
    intensity_index = region_data["intensity"]["index"]

    generation_mix = region_data["generationmix"]
    fuel_dict = {item["fuel"]: item["perc"] for item in generation_mix}

    payload = {
        "region": str(region_name),
        "window_start": str(from_time),
        "window_end": str(to_time),
        "emission_of_carbon_dioxide_per_kWh_of_electricity": float(intensity_forecast),
        "intensity_level": str(intensity_index),
        "solar_percentage": float(fuel_dict.get("solar", 0)),
        "wind_percentage": float(fuel_dict.get("wind", 0)),
        "coal_percentage": float(fuel_dict.get("coal", 0)),
        "gas_percentage": float(fuel_dict.get("gas", 0)),
        "nuclear_percentage": float(fuel_dict.get("nuclear", 0)),
        "processed_with_formatter": True,
        "updated_at": str(datetime.now(timezone.utc).isoformat())
    }
     
    return payload

def load_to_bigquery(row_data):
    client = bigquery.Client()
    table_id = "carbon-monitor-pipeline.carbon_data.grid_metrics"

    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_APPEND",
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
    )

    json_line = json.dumps(row_data) + "\n"
    job = client.load_table_from_string(json_line, table_id, job_config=job_config)
    job.result() 
    print("Successfully loaded rows to BigQuery.")

def run_pipeline():
    raw = extract_grid_data()
    metrics = transform_data(raw)
    load_to_bigquery(metrics)

if __name__ == "__main__":
    run_pipeline()