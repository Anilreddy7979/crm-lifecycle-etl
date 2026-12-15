import pandas as pd

from src.transform import (
    normalize_leads,
    VALID_LEAD_STATUSES,
    remove_duplicate_activities,
)

from src.transform import normalize_leads, VALID_LEAD_STATUSES




def test_duplicate_activities_are_preserved():
    activities = pd.DataFrame({
        "activity_id": ["A001", "A002", "A001"],
        "lead_id": ["L001", "L002", "L001"],
        "activity_type": ["call", "meeting", "call"],
    })

    clean, duplicates = remove_duplicate_activities(activities)

    assert len(clean) == 2
    assert len(duplicates) == 1

    assert duplicates.iloc[0]["activity_id"] == "A001"
    assert duplicates.iloc[0]["rejection_reason"] == "duplicate_activity"



def create_test_leads():
    return pd.DataFrame({
        "lead_id": ["L001", "L002", "L003", "L004"],
        "first_name": ["Anil", "Rahul", "Kiran", "Ravi"],
        "last_name": ["Reddy", "Kumar", "Rao", "Sharma"],
        "email": [
            "  ANIL@GMAIL.COM  ",
            None,
            "invalid-email",
            "test@example.com",
        ],
        "company": ["A", "B", "C", "D"],
        "lead_status": ["New", "Working", "Qualified", "Lost"],
        "phone": ["9876543210", "9876543211", None, "9876543213"],
"company_size": [10, 20, 30, 40],
"industry": ["IT", "Finance", "Retail", "IT"],
"country": ["India", "USA", "UK", "India"],
"source": ["Website", "Referral", "LinkedIn", "Website"],
"owner": ["A", "B", "C", "D"],
"created_date": [
    "2026-11-01",
    "2026-11-02",
    "2026-11-03",
    "2026-11-04",
]
    })


def test_email_validation():
    leads = normalize_leads(create_test_leads())

    assert leads.loc[0, "email"] == "anil@gmail.com"
    assert leads.loc[1, "email"] is pd.NA
    assert leads.loc[2, "email"] is pd.NA
    assert leads.loc[3, "email"] == "test@example.com"


def test_invalid_and_missing_emails_are_retained():
    leads = normalize_leads(create_test_leads())

    assert len(leads) == 4
    assert "L002" in leads["lead_id"].values
    assert "L003" in leads["lead_id"].values


def test_all_dataset_statuses_are_supported():
    leads = pd.read_csv("data/raw/leads.csv")

    statuses = set(
        leads["lead_status"]
        .astype("string")
        .str.strip()
        .str.lower()
        .dropna()
    )

    assert statuses.issubset(VALID_LEAD_STATUSES)