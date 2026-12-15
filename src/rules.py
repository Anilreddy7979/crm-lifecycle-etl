
import pandas as pd


AS_OF_DATE = pd.Timestamp("2026-11-16")

ACTIVITY_WEIGHTS = {
    "demo_request": 20,
    "meeting": 15,
    "call": 10,
    "form_submit": 8,
    "web_visit": 3,
    "email_open": 1,
}


def calculate_lead_scores(activities,as_of_date=AS_OF_DATE):
    """
    Calculate engagement scores using recent lead activities.
    """

    activities = activities.copy()

    as_of_date = pd.Timestamp(as_of_date)
    start_date = as_of_date - pd.Timedelta(days=30)

    recent_activities = activities[
        (activities["activity_date"] >= start_date)
        & (activities["activity_date"] <= as_of_date)
    ].copy()

    recent_activities["score"] = (
        recent_activities["activity_type"]
        .map(ACTIVITY_WEIGHTS)
        .fillna(0)
    )

    lead_scores = (
        recent_activities
        .groupby("lead_id")["score"]
        .sum()
        .reset_index()
    )

    lead_scores = lead_scores.rename(
        columns={"score": "lead_score"}
    )

    return lead_scores





def assign_priority(score):
    """
    Convert an engagement score into a priority level.
    """

    if score >= 40:
        return "High"

    elif score >= 20:
        return "Medium"

    return "Low"





def route_leads(clean_data, lead_scores, as_of_date=AS_OF_DATE):
    
    """
    Assign each lead exactly one lifecycle stage and team.
    The first matching rule takes precedence.
    """
    as_of_date = pd.Timestamp(as_of_date)

    leads = clean_data["leads"].copy()

    activities = clean_data["activities"]
    opportunities = clean_data["opportunities"]
    orders = clean_data["orders"]
    tickets = clean_data["tickets"]

    # Add scores to all leads, including those without recent activity.
    score_map = lead_scores.set_index("lead_id")["lead_score"]

    leads["lead_score"] = (
        leads["lead_id"].map(score_map).fillna(0)
    )

    # Prepare lookup sets for faster routing.
    unresolved_high_tickets = set(
        tickets.loc[
            (tickets["severity"] == "high")
            & (tickets["status"].isin(["open", "pending", "escalated"])),
            "lead_id"
        ]
    )

    
    renewal_leads = set(
        orders.loc[
            (orders["contract_end_date"] >= as_of_date)
            & (
                orders["contract_end_date"]
                <= as_of_date + pd.Timedelta(days=30)
            ),
            "lead_id"
        ]
    )


    recent_order_leads = set(
        orders.loc[
            (orders["order_date"] >= AS_OF_DATE - pd.Timedelta(days=30))
            & (orders["order_date"] <= AS_OF_DATE),
            "lead_id"
        ]
    )

    existing_customer_leads = set(orders["lead_id"])

    closed_lost_leads = set(
        opportunities.loc[
            opportunities["stage"] == "closed lost",
            "lead_id"
        ]
    )

    active_opportunity_leads = set(
        opportunities.loc[
            opportunities["stage"].isin(
                ["qualification", "proposal", "negotiation"]
            ),
            "lead_id"
        ]
    )

    recent_activity_leads = set(
        activities.loc[
            (activities["activity_date"] >= AS_OF_DATE - pd.Timedelta(days=30))
            & (activities["activity_date"] <= AS_OF_DATE),
            "lead_id"
        ]
    )

    results = []

    for _, lead in leads.iterrows():

        lead_id = lead["lead_id"]
        status = lead["lead_status"]
        company_size = lead["company_size"]

        score = int(lead["lead_score"])

        priority = assign_priority(score)

        stage = None
        team = None
        reason = None

        # Rule 1: High-severity unresolved support issue
        if lead_id in unresolved_high_tickets:
            stage = "Support Required"
            team = "Service"
            reason = "High-severity unresolved support ticket."

        # Rule 2: Contract renewal approaching
        elif lead_id in renewal_leads:
            stage = "Renewal Due"
            team = "Renewals"
            reason = "Contract ending within 30 days."

        # Rule 3: Recently purchased customer
        elif lead_id in recent_order_leads:
            stage = "New Customer"
            team = "Customer Success"
            reason = "Order placed within the last 30 days."

        # Rule 4: Existing customer
        elif lead_id in existing_customer_leads:
            stage = "Existing Customer"
            team = "Account Management"
            reason = "Existing customer with an order."

        # Rule 5: Lost opportunity
        elif lead_id in closed_lost_leads:
            stage = "Opportunity Lost"
            team = "Win-back"
            reason = "Opportunity was closed lost."

        # Rule 6: Qualified lead or active opportunity
        elif (
            status in ["qualified", "working"]
            or lead_id in active_opportunity_leads
        ):
            stage = "Qualified Lead"

            if pd.notna(company_size) and company_size >= 250:
                team = "Enterprise Sales"
            else:
                team = "Inside Sales"

            reason = "Qualified lead or active sales opportunity."

        # Rule 7: New lead
        elif status == "new":
            stage = "New Lead"
            team = "Inside Sales"
            reason = "New lead requiring initial sales follow-up."

        # Rule 8: Previously lost lead with renewed activity
                # Rule 8: Previously lost lead with renewed activity
        elif (
            status == "lost"
            and lead_id in recent_activity_leads
            and lead_id not in closed_lost_leads
        ):
            stage = "Reactivation Required"
            team = "Reactivation"
            reason = (
                "Previously lost lead has recent activity "
                "and no closed-lost opportunity."
            )

        # Rule 9: Default nurture
        else:
            stage = "Nurture Required"
            team = "Marketing Nurture"
            reason = "No higher-priority lifecycle condition matched."

        results.append({
            "lead_id": lead_id,
            "lifecycle_stage": stage,
            "assigned_team": team,
            "lead_score": score,
            "priority": priority,
            "routing_reason": reason,
        })

    return pd.DataFrame(results)

