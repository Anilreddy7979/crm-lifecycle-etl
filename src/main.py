
import argparse
from pathlib import Path

import pandas as pd

from src.extract import extract_data
from src.transform import transform_data
from src.rules import calculate_lead_scores, route_leads
from src.load import load_data, export_outputs


PROJECT_ROOT = Path(__file__).resolve().parent.parent



def validate_routing(clean_data, routed_data):
    """Validate routing output before loading into the warehouse."""

    if len(routed_data) != len(clean_data["leads"]):
        raise ValueError(
            "Not every clean lead received a routing record."
        )

    if routed_data["lead_id"].isna().any():
        raise ValueError("Routing contains missing lead IDs.")

    if routed_data["lead_id"].nunique() != len(routed_data):
        raise ValueError("Duplicate lead routing records detected.")

    required_columns = [
        "lifecycle_stage",
        "assigned_team",
        "priority",
        "routing_reason",
    ]

    if routed_data[required_columns].isna().any().any():
        raise ValueError("Routing contains missing required values.")

    return True



def run_pipeline(as_of_date):

    print("\n========== CRM ETL PIPELINE ==========")
    print(f"Processing date: {as_of_date}")

    # Step 1: Extract
    raw_data = extract_data(PROJECT_ROOT / "data" / "raw")

    # Step 2: Transform
    clean_data, audit = transform_data(raw_data)

    print("\n========== DATA TRANSFORMATION ==========")

    for table_name, dataframe in clean_data.items():
        print(f"{table_name:20} Clean rows: {len(dataframe)}")

    # Step 3: Calculate scores and route leads
    lead_scores = calculate_lead_scores(
    clean_data["activities"],
    as_of_date=as_of_date,)

    routed_data = route_leads(
        clean_data,
        lead_scores,
        as_of_date=as_of_date,)
    # Validate routing before loading
    validate_routing(clean_data, routed_data)

    print("\n========== LEAD ROUTING ==========")
    print(f"Total routed leads: {len(routed_data)}")
    print(f"Unique leads: {routed_data['lead_id'].nunique()}")

    # Validate routing before loading.
    if len(routed_data) != len(clean_data["leads"]):
        raise ValueError("Not every clean lead received a routing record.")

    if routed_data["lead_id"].nunique() != len(routed_data):
        raise ValueError("Duplicate lead routing records detected.")

    if routed_data[
        ["lifecycle_stage", "assigned_team", "priority", "routing_reason"]
    ].isna().any().any():
        raise ValueError("Routing contains missing required values.")

    # Step 4: Load into SQLite
    db_path = PROJECT_ROOT / "output" / "crm_warehouse.db"

    run_id = load_data(
        clean_data=clean_data,
        routed_data=routed_data,
        db_path=db_path,
        as_of_date=as_of_date,
    )


        # Step 5: Export team queues and rejection reports
    export_outputs(
        clean_data=clean_data,
        routed_data=routed_data,
        audit=audit,
        output_dir=PROJECT_ROOT / "output",
    )

    print("\nPipeline completed successfully.")
    print(f"Run ID: {run_id}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="CRM Lifecycle ETL Pipeline"
    )

    parser.add_argument(
        "--as-of-date",
        required=True,
        help="Processing date in YYYY-MM-DD format",
    )

    args = parser.parse_args()

    try:
        processing_date = pd.Timestamp(args.as_of_date)

        if processing_date.strftime("%Y-%m-%d") != args.as_of_date:
            raise ValueError("Use YYYY-MM-DD date format.")

        run_pipeline(processing_date.strftime("%Y-%m-%d"))

    except Exception as error:
        print(f"\nPIPELINE FAILED: {error}")
        raise
