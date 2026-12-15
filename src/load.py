
import sqlite3
from pathlib import Path

import pandas as pd


RULE_VERSION = "1.0"


def prepare_dataframe(df, run_id):
    """
    Prepare a DataFrame for storage in SQLite.
    """

    df = df.copy()

    # Convert datetime columns into readable strings.
    for column in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[column]):
            df[column] = df[column].astype("string")

    # Replace missing values with SQLite-compatible NULL values.
    df = df.astype(object).where(pd.notna(df), None)

    # Track which ETL run produced each record.
    df["run_id"] = run_id

    return df


def load_data(
    clean_data,
    routed_data,
    db_path,
    as_of_date,
    rule_version=RULE_VERSION,
):
    """
    Load cleaned CRM tables and routing results into SQLite.

    Re-running the same date and rule version replaces that run's
    snapshot without deleting historical runs.
    """

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    run_id = f"{as_of_date}_v{rule_version}"

    tables = {
        "leads": clean_data["leads"],
        "activities": clean_data["activities"],
        "opportunities": clean_data["opportunities"],
        "orders": clean_data["orders"],
        "tickets": clean_data["tickets"],
        "lead_routing": routed_data,
    }

    with sqlite3.connect(db_path) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS etl_runs (
                run_id TEXT PRIMARY KEY,
                as_of_date TEXT NOT NULL,
                rule_version TEXT NOT NULL,
                loaded_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Remove an earlier copy of this exact run.
        # Other dates and rule versions remain untouched.
        for table_name in tables:

            table_exists = connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table' AND name = ?
                """,
                (table_name,),
            ).fetchone()

            if table_exists:
                connection.execute(
                    f"DELETE FROM {table_name} WHERE run_id = ?",
                    (run_id,),
                )

        connection.execute(
            "DELETE FROM etl_runs WHERE run_id = ?",
            (run_id,),
        )

        for table_name, dataframe in tables.items():

            prepared = prepare_dataframe(dataframe, run_id)

            prepared.to_sql(
                table_name,
                connection,
                if_exists="append",
                index=False,
            )

            print(
                f"{table_name:20} "
                f"Rows loaded: {len(prepared)}"
            )

        connection.execute(
            """
            INSERT INTO etl_runs (run_id, as_of_date, rule_version)
            VALUES (?, ?, ?)
            """,
            (run_id, str(as_of_date), rule_version),
        )

    print("\n========== DATABASE LOAD COMPLETE ==========")
    print(f"Database: {db_path}")
    print(f"Run ID: {run_id}")
    print("=============================================\n")

    return run_id






def export_outputs(clean_data, routed_data, audit, output_dir):
    """
    Export team queues, rejected records, and duplicate mappings.
    """

    output_dir = Path(output_dir)

    queues_dir = output_dir / "queues"
    rejects_dir = output_dir / "rejects"

    queues_dir.mkdir(parents=True, exist_ok=True)
    rejects_dir.mkdir(parents=True, exist_ok=True)

    # 1. Prepare lead routing information with contact details.
    leads = clean_data["leads"]

    queue_data = leads.merge(
        routed_data,
        on="lead_id",
        how="inner",
        validate="one_to_one",
    )

    queue_columns = [
    "lead_id",
    "first_name",
    "last_name",
    "email",
    "phone",
    "company",
    "country",
    "source",
    "lead_status",
    "lifecycle_stage",
    "assigned_team",  
    "lead_score",
    "priority",
    "routing_reason",
]

    # Keep only columns available in the source data.
    queue_columns = [
        column for column in queue_columns
        if column in queue_data.columns
    ]

    queue_data = queue_data[queue_columns]

    # 2. Export a CSV for every assigned team.
    teams = [
        "Inside Sales",
        "Enterprise Sales",
        "Service",
        "Renewals",
        "Customer Success",
        "Account Management",
        "Win-back",
        "Reactivation",
        "Marketing Nurture",
    ]

    print("\n========== TEAM QUEUE EXPORT ==========")

    for team in teams:

        team_data = queue_data[
            queue_data["assigned_team"] == team
        ].copy()

        file_name = team.lower().replace(" ", "_") + ".csv"

        team_data.to_csv(
            queues_dir / file_name,
            index=False,
        )

        print(f"{team:22} Rows exported: {len(team_data)}")

    # 3. Export quarantined records.
    print("\n========== REJECTION EXPORT ==========")

    quarantine = audit.get("quarantine", {})

    for table_name, dataframe in quarantine.items():

        rejected = dataframe.copy()

        if "rejection_reason" not in rejected.columns:
            rejected["rejection_reason"] = pd.Series(
                dtype="object"
            )

        rejected.to_csv(
            rejects_dir / f"{table_name}_rejected.csv",
            index=False,
        )

        print(
            f"{table_name:20} "
            f"Rejected rows: {len(rejected)}"
        )


    
    # 4. Export duplicate activities.
    duplicate_activities = audit.get(
        "duplicate_activities",
        pd.DataFrame()
    )

    duplicate_activities.to_csv(
        rejects_dir / "duplicate_activities.csv",
        index=False,
    )

    print(
        f"Duplicate activities exported: {len(duplicate_activities)}"
    )


    # 5. Export duplicate lead mapping.
    duplicate_mapping = audit.get("duplicate_lead_mapping", {})

    mapping_df = pd.DataFrame(
        list(duplicate_mapping.items()),
        columns=["duplicate_lead_id", "canonical_lead_id"],
    )

    mapping_df.to_csv(
        rejects_dir / "duplicate_lead_mapping.csv",
        index=False,
    )

    print(
        f"\nDuplicate mappings exported: {len(mapping_df)}"
    )

    print("\nCSV exports completed successfully.")
