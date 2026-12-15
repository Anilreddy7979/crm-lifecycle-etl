
import pandas as pd


AS_OF_DATE = pd.Timestamp("2026-11-16")

RENEWAL_WINDOW_DAYS = 30

ENTERPRISE_SIZE_THRESHOLD = 250

VALID_LEAD_STATUSES = {
    "new",
    "qualified",
    "working",
    "converted",
    "disqualified",
    "lost",
}




def normalize_leads(leads):
    """
    Standardize lead text fields and normalize lead statuses.
    """

    leads = leads.copy()

    # Clean text fields
    text_columns = [
        "first_name",
        "last_name",
        "email",
        "phone",
        "company",
        "industry",
        "country",
        "source",
        "lead_status",
        "owner",
    ]

    for column in text_columns:
        leads[column] = leads[column].astype("string").str.strip()

        leads[column] = leads[column].replace("", pd.NA)

    # Normalize email addresses
    leads["email"] = leads["email"].str.lower()

    # Normalize lead statuses
    leads["lead_status"] = leads["lead_status"].str.lower()

    return leads



def clean_lead_fields(leads):
    """
    Convert company size and creation date into consistent formats.
    """

    leads = leads.copy()

    # Convert company size to numeric values
    leads["company_size"] = pd.to_numeric(
        leads["company_size"],
        errors="coerce"
    )

    # Parse dates using mixed-format support
    leads["created_date"] = pd.to_datetime(
        leads["created_date"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    return leads



def deduplicate_leads(leads):
    """
    Keep the earliest lead record for each normalized email.
    Return clean leads and a duplicate ID mapping.
    """

    leads = leads.copy()

    # Separate records with and without email
    valid_email = leads[leads["email"].notna()].copy()
    missing_email = leads[leads["email"].isna()].copy()

    # Sort by creation date and lead ID
    valid_email = valid_email.sort_values(
        by=["created_date", "lead_id"],
        ascending=[True, True]
    )

    # Keep the earliest record for each email
    duplicates = valid_email[
        valid_email.duplicated(subset=["email"], keep="first")
    ]

    duplicate_mapping = {}

    for _, row in duplicates.iterrows():
        canonical = valid_email[
            valid_email["email"] == row["email"]
        ].iloc[0]

        duplicate_mapping[row["lead_id"]] = canonical["lead_id"]

    # Keep only canonical records
    clean_valid = valid_email.drop_duplicates(
        subset=["email"],
        keep="first"
    )

    # Preserve records without email
    clean_leads = pd.concat(
        [clean_valid, missing_email],
        ignore_index=True
    )

    return clean_leads, duplicate_mapping




def remap_related_records(data, duplicate_mapping):
    """
    Replace duplicate lead IDs with canonical lead IDs
    in all related datasets.
    """

    related_tables = [
        "activities",
        "opportunities",
        "orders",
        "tickets",
    ]

    updated_data = data.copy()

    for table_name in related_tables:

        df = updated_data[table_name].copy()

        df["lead_id"] = df["lead_id"].replace(
            duplicate_mapping
        )

        updated_data[table_name] = df

    return updated_data


