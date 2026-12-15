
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



def validate_email_format(email):
    """
    Check whether an email has a basic valid format.
    """
    import re

    if pd.isna(email):
        return False

    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

    return bool(re.match(pattern, str(email)))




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
    # Replace invalid email addresses with missing values.
    invalid_email_mask = (
        leads["email"].notna()
        & ~leads["email"].apply(validate_email_format)
    )

    leads.loc[invalid_email_mask, "email"] = pd.NA

    # Normalize lead statuses
    leads["lead_status"] = leads["lead_status"].str.lower()

    return leads




def validate_email_addresses(leads):
    """
    Validate email formats without automatically rejecting leads.
    Missing and invalid emails are excluded from email-based deduplication.
    """

    leads = leads.copy()

    email_pattern = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
        r"@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
    )

    valid_mask = leads["email"].str.fullmatch(
        email_pattern,
        na=False
    )

    missing_mask = leads["email"].isna()

    leads["email_validation_status"] = "invalid"

    leads.loc[valid_mask, "email_validation_status"] = "valid"
    leads.loc[missing_mask, "email_validation_status"] = "missing"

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
    
    if "email_validation_status" in leads.columns:
        valid_email = leads[
            leads["email_validation_status"] == "valid"
        ].copy()

        missing_email = leads[
            leads["email_validation_status"] != "valid"
        ].copy()
    else:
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




def remove_duplicate_activities(activities):
    """
    Remove exact duplicate activity records
    and return duplicates separately for auditing.
    """

    activities = activities.copy()

    duplicate_mask = activities.duplicated(keep="first")

    duplicate_activities = activities.loc[duplicate_mask].copy()

    duplicate_activities["rejection_reason"] = "duplicate_activity"

    clean_activities = activities.loc[~duplicate_mask].copy()

    print("Duplicate activities removed:", len(duplicate_activities))

    return clean_activities, duplicate_activities



def validate_foreign_keys(leads, related_data):
    """
    Check whether all related records reference valid lead IDs.
    """

    valid_lead_ids = set(leads["lead_id"])

    results = {}

    for table_name in [
        "activities",
        "opportunities",
        "orders",
        "tickets",
    ]:
        df = related_data[table_name]

        invalid_rows = df[
            ~df["lead_id"].isin(valid_lead_ids)
        ]

        results[table_name] = len(invalid_rows)

    return results



def quarantine_invalid_foreign_keys(leads, related_data):
    """
    Separate records with invalid lead IDs and preserve
    their original data with a rejection reason.
    """

    valid_lead_ids = set(leads["lead_id"])

    clean_data = {}
    quarantine = {}

    for table_name, df in related_data.items():

        invalid_mask = ~df["lead_id"].isin(valid_lead_ids)

        invalid_rows = df[invalid_mask].copy()
        valid_rows = df[~invalid_mask].copy()

        if not invalid_rows.empty:
            invalid_rows["rejection_reason"] = (
                "Referenced lead_id does not exist"
            )

        clean_data[table_name] = valid_rows
        quarantine[table_name] = invalid_rows

    return clean_data, quarantine




def clean_related_data(data):
    """
    Clean dates, amounts and text fields in related datasets.
    """

    data = {
        table_name: df.copy()
        for table_name, df in data.items()
    }

    # Standardize date columns
    date_columns = {
        "activities": ["activity_date"],
        "opportunities": ["close_date"],
        "orders": ["order_date", "contract_end_date"],
        "tickets": ["opened_date"],
    }

    for table_name, columns in date_columns.items():

        for column in columns:
            data[table_name][column] = pd.to_datetime(
                data[table_name][column],
                format="mixed",
                dayfirst=True,
                errors="coerce"
            )

    # Standardize monetary amounts
    for table_name in ["opportunities", "orders"]:

        data[table_name]["amount"] = pd.to_numeric(
            data[table_name]["amount"]
            .astype("string")
            .str.replace(r"[$,]", "", regex=True)
            .str.strip(),
            errors="coerce"
        )

    # Normalize text fields
    text_columns = {
        "opportunities": ["stage"],
        "tickets": ["status", "severity"],
    }

    for table_name, columns in text_columns.items():

        for column in columns:
            data[table_name][column] = (
                data[table_name][column]
                .astype("string")
                .str.strip()
                .str.lower()
            )

    return data




def normalize_country_and_phone(leads):
    """
    Standardize country names and clean phone numbers.
    """

    leads = leads.copy()

    # Normalize country names
    country_mapping = {
        "india": "India",
        "in": "India",
        "usa": "United States",
        "us": "United States",
        "united states": "United States",
        "uk": "United Kingdom",
        "united kingdom": "United Kingdom",
        "germany": "Germany",
        "uae": "UAE",
    }

    leads["country"] = (
        leads["country"]
        .str.lower()
        .map(country_mapping)
    )

    # Clean phone numbers
    leads["phone"] = (
        leads["phone"]
        .str.replace(r"\D", "", regex=True)
    )

    # Remove numbers that are too short
    leads.loc[
        leads["phone"].str.len() < 10,
        "phone"
    ] = pd.NA

    return leads





def transform_data(raw_data):
    """
    Run the complete cleaning and transformation process.
    """

    # Step 1: Normalize and clean leads
    leads = normalize_leads(raw_data["leads"])
    leads = clean_lead_fields(leads)
    leads = validate_email_addresses(leads)
    leads = normalize_country_and_phone(leads)

    # Step 2: Remove duplicate leads
    leads, duplicate_mapping = deduplicate_leads(leads)

    # Step 3: Remap related records
    updated_data = remap_related_records(
        raw_data,
        duplicate_mapping
    )

    # Step 4: Separate related datasets
    related_data = {
        name: df
        for name, df in updated_data.items()
        if name != "leads"
    }

    # Step 5: Quarantine invalid foreign keys
    clean_data, quarantine = quarantine_invalid_foreign_keys(
        leads,
        related_data
    )

    # Step 6: Remove duplicate activities and preserve them
    clean_activities, duplicate_activities = remove_duplicate_activities(
        clean_data["activities"]
    )

    clean_data["activities"] = clean_activities

    # Step 7: Clean dates, amounts and statuses
    clean_data = clean_related_data(clean_data)

    # Step 8: Return transformed datasets and audit information
    return {
        "leads": leads,
        **clean_data,
    }, {
        "duplicate_lead_mapping": duplicate_mapping,
        "quarantine": quarantine,
        "duplicate_activities": duplicate_activities,
    }






