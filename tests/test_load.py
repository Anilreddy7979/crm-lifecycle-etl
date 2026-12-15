
import sqlite3
import pandas as pd

from src.load import load_data


def sample_data():
    """Create small datasets for testing database loading."""

    clean_data = {
        "leads": pd.DataFrame([
            {"lead_id": "L001", "first_name": "Test"}
        ]),
        "activities": pd.DataFrame([
            {"activity_id": "A001", "lead_id": "L001"}
        ]),
        "opportunities": pd.DataFrame([
            {"opp_id": "O001", "lead_id": "L001"}
        ]),
        "orders": pd.DataFrame([
            {"order_id": "ORD001", "lead_id": "L001"}
        ]),
        "tickets": pd.DataFrame([
            {"ticket_id": "T001", "lead_id": "L001"}
        ]),
    }

    routed_data = pd.DataFrame([
        {
            "lead_id": "L001",
            "lifecycle_stage": "New Lead",
            "assigned_team": "Inside Sales",
            "lead_score": 10,
            "priority": "Low",
            "routing_reason": "New lead",
        }
    ])

    return clean_data, routed_data


def test_idempotent_loading(tmp_path):
    """Loading the same run twice should not duplicate records."""

    clean_data, routed_data = sample_data()
    db_path = tmp_path / "test.db"

    load_data(clean_data, routed_data, db_path, "2026-11-16")
    load_data(clean_data, routed_data, db_path, "2026-11-16")

    conn = sqlite3.connect(db_path)

    lead_count = conn.execute(
        "SELECT COUNT(*) FROM leads"
    ).fetchone()[0]

    run_count = conn.execute(
        "SELECT COUNT(*) FROM etl_runs"
    ).fetchone()[0]

    conn.close()

    assert lead_count == 1
    assert run_count == 1


def test_rule_versioning_preserves_history(tmp_path):
    """A new rule version should preserve the previous run."""

    clean_data, routed_data = sample_data()
    db_path = tmp_path / "version_test.db"

    load_data(
        clean_data, routed_data, db_path,
        "2026-11-16", rule_version="1.0"
    )

    load_data(
        clean_data, routed_data, db_path,
        "2026-11-16", rule_version="1.1"
    )

    conn = sqlite3.connect(db_path)

    run_count = conn.execute(
        "SELECT COUNT(*) FROM etl_runs"
    ).fetchone()[0]

    lead_count = conn.execute(
        "SELECT COUNT(*) FROM leads"
    ).fetchone()[0]

    conn.close()

    assert run_count == 2
    assert lead_count == 2
