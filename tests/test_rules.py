
import pandas as pd

from src.rules import (
    assign_priority,
    calculate_lead_scores,
    route_leads,
)


def test_assign_priority():
    assert assign_priority(45) == "High"
    assert assign_priority(25) == "Medium"
    assert assign_priority(10) == "Low"


def test_calculate_lead_scores():
    activities = pd.DataFrame({
        "lead_id": ["L001", "L001", "L002"],
        "activity_type": ["demo_request", "call", "email_open"],
        "activity_date": pd.to_datetime([
            "2026-11-10",
            "2026-11-12",
            "2026-11-11",
        ]),
    })

    scores = calculate_lead_scores(activities)
    score_map = scores.set_index("lead_id")["lead_score"]

    assert score_map["L001"] == 30
    assert score_map["L002"] == 1


def test_route_every_lead_once():
    leads = pd.DataFrame({
        "lead_id": ["L001", "L002"],
        "lead_status": ["new", "qualified"],
        "company_size": [50, 500],
    })

    empty = pd.DataFrame(columns=["lead_id"])

    clean_data = {
        "leads": leads,
        "activities": pd.DataFrame(
            columns=["lead_id", "activity_date", "activity_type"]
        ),
        "opportunities": pd.DataFrame(
            columns=["lead_id", "stage"]
        ),
        "orders": pd.DataFrame(
            columns=["lead_id", "order_date", "contract_end_date"]
        ),
        "tickets": pd.DataFrame(
            columns=["lead_id", "severity", "status"]
        ),
    }

    scores = pd.DataFrame(columns=["lead_id", "lead_score"])

    routed = route_leads(clean_data, scores)

    assert len(routed) == 2
    assert routed["lead_id"].nunique() == 2
    assert routed["lifecycle_stage"].notna().all()
    assert routed["assigned_team"].notna().all()
    assert routed.loc[
        routed["lead_id"] == "L001", "assigned_team"
    ].iloc[0] == "Inside Sales"
    assert routed.loc[
        routed["lead_id"] == "L002", "assigned_team"
    ].iloc[0] == "Enterprise Sales"
