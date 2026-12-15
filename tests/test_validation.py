
import pandas as pd
import pytest

from src.main import validate_routing


def sample_data():
    clean_data = {
        "leads": pd.DataFrame([
            {"lead_id": "L001"},
            {"lead_id": "L002"},
        ])
    }

    routed_data = pd.DataFrame([
        {
            "lead_id": "L001",
            "lifecycle_stage": "New Lead",
            "assigned_team": "Inside Sales",
            "priority": "Low",
            "routing_reason": "New lead",
        },
        {
            "lead_id": "L002",
            "lifecycle_stage": "Qualified Lead",
            "assigned_team": "Enterprise Sales",
            "priority": "High",
            "routing_reason": "Qualified lead",
        },
    ])

    return clean_data, routed_data


def test_valid_routing():
    clean_data, routed_data = sample_data()

    assert validate_routing(clean_data, routed_data) is True


def test_missing_routing_record():
    clean_data, routed_data = sample_data()
    routed_data = routed_data.iloc[:1]

    with pytest.raises(ValueError, match="Not every clean lead"):
        validate_routing(clean_data, routed_data)


def test_duplicate_lead_id():
    clean_data, routed_data = sample_data()
    routed_data.loc[1, "lead_id"] = "L001"

    with pytest.raises(ValueError, match="Duplicate lead routing"):
        validate_routing(clean_data, routed_data)


def test_missing_required_value():
    clean_data, routed_data = sample_data()
    routed_data.loc[0, "assigned_team"] = None

    with pytest.raises(ValueError, match="missing required values"):
        validate_routing(clean_data, routed_data)


def test_missing_lead_id():
    clean_data, routed_data = sample_data()
    routed_data.loc[0, "lead_id"] = None

    with pytest.raises(ValueError, match="missing lead IDs"):
        validate_routing(clean_data, routed_data)
