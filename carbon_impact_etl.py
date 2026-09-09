import os
import io
import json
import requests
from datetime import datetime, timezone
from google.cloud import bigquery

# Fixed API route path (/england endpoint can also be included)
API_URL = "https://api.carbonintensity.org.uk/regional/regionid/15" 

def extract_grid_data():
    response = requests.get(API_URL, headers={"Accept": "application/json"})
    if response.status_code != 200:
        raise Exception(f"API Error: Status {response.status_code}")
    return response.json()

def transform_data(raw_json):
    data_list = raw_json.get("data", [])
    if not data_list:
        raise KeyError("Could not find 'data' key array in API response.")
        
    region_wrapper = data_list[0]
    region_name = region_wrapper.get("shortname", "England")
    
    metrics_list = region_wrapper.get("data", [])
    if not metrics_list:
        raise KeyError("Could not find nested timelines tracking array.")
        
    grid_metrics = metrics_list[0]
    from_time = grid_metrics.get("from")
    to_time = grid_metrics.get("to")
    
    intensity_forecast = grid_metrics.get("intensity", {}).get("forecast", 0)
    intensity_index = grid_metrics.get("intensity", {}).get("index", "unknown")
    
    generation_mix = grid_metrics.get("generationmix", [])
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

SCHEMA = [
    bigquery.SchemaField("region", "STRING"),
    bigquery.SchemaField("window_start", "STRING"),
    bigquery.SchemaField("window_end", "STRING"),
    bigquery.SchemaField("emission_of_carbon_dioxide_per_kWh_of_electricity", "FLOAT"),
    bigquery.SchemaField("intensity_level", "STRING"),
    bigquery.SchemaField("solar_percentage", "FLOAT"),
    bigquery.SchemaField("wind_percentage", "FLOAT"),
    bigquery.SchemaField("coal_percentage", "FLOAT"),
    bigquery.SchemaField("gas_percentage", "FLOAT"),
    bigquery.SchemaField("nuclear_percentage", "FLOAT"),
    bigquery.SchemaField("processed_with_formatter", "BOOLEAN"),
    bigquery.SchemaField("updated_at", "STRING"),
]

def load_to_bigquery(row_data):
    client = bigquery.Client()
    table_id = "carbon-monitor-pipeline.carbon_data.grid_metrics"

    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_APPEND",
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        schema=SCHEMA,
    )

    json_line = json.dumps(row_data) + "\n"
    string_file_stream = io.StringIO(json_line)
    job = client.load_table_from_file(string_file_stream, table_id, job_config=job_config)
    try:
        job.result()
    except Exception:
        for error in job.errors or []:
            print(f"BigQuery load error: {error}")
        raise
    print("Successfully loaded rows to BigQuery.")

def run_pipeline():
    raw = extract_grid_data()
    metrics = transform_data(raw)
    load_to_bigquery(metrics)

if __name__ == "__main__":
    run_pipeline()
