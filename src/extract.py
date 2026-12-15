
from pathlib import Path
import pandas as pd


def extract_data(data_dir):
    """
    Read the five source CSV files and return them as DataFrames.
    """

    data_dir = Path(data_dir)

    file_names = {
        "leads": "leads.csv",
        "activities": "activities.csv",
        "opportunities": "opportunities.csv",
        "orders": "orders.csv",
        "tickets": "tickets.csv",
    }

    extracted_data = {}

    print("\n========== DATA EXTRACTION ==========")

    for table_name, file_name in file_names.items():

        file_path = data_dir / file_name

        if not file_path.exists():
            raise FileNotFoundError(
                f"Required source file not found: {file_path}"
            )

        df = pd.read_csv(file_path)

        extracted_data[table_name] = df

        print(
            f"{table_name.capitalize():15} "
            f"Rows extracted: {len(df)}"
        )

    print("=====================================\n")

    return extracted_data
