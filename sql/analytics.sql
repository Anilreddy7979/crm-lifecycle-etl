
-- =========================================================
-- CRM LIFECYCLE ETL: ANALYTICS QUERIES
-- Uses the latest successfully recorded ETL run.
-- =========================================================


-- 1. Lead count per lifecycle stage

WITH latest_run AS (
    SELECT run_id
    FROM etl_runs
    ORDER BY loaded_at DESC
    LIMIT 1
)
SELECT
    lifecycle_stage,
    COUNT(*) AS lead_count
FROM lead_routing
WHERE run_id = (SELECT run_id FROM latest_run)
GROUP BY lifecycle_stage
ORDER BY lead_count DESC;


-- 2. Workload per team and priority

WITH latest_run AS (
    SELECT run_id
    FROM etl_runs
    ORDER BY loaded_at DESC
    LIMIT 1
)
SELECT
    assigned_team,
    priority,
    COUNT(*) AS lead_count
FROM lead_routing
WHERE run_id = (SELECT run_id FROM latest_run)
GROUP BY assigned_team, priority
ORDER BY assigned_team, priority;


-- 3. Customer lifetime value for accounts in the renewal window
-- Renewal window: as-of date through the next 30 days.
-- Customer lifetime value: sum of all their order amounts.

WITH latest_run AS (
    SELECT run_id, as_of_date
    FROM etl_runs
    ORDER BY loaded_at DESC
    LIMIT 1
),
customer_value AS (
    SELECT
        lead_id,
        SUM(amount) AS lifetime_value
    FROM orders
    WHERE run_id = (SELECT run_id FROM latest_run)
    GROUP BY lead_id
)
SELECT
    o.lead_id,
    MAX(o.contract_end_date) AS contract_end_date,
    COALESCE(cv.lifetime_value, 0) AS lifetime_value
FROM orders o
JOIN latest_run lr ON o.run_id = lr.run_id
LEFT JOIN customer_value cv ON o.lead_id = cv.lead_id
WHERE DATE(o.contract_end_date)
    BETWEEN DATE(lr.as_of_date)
    AND DATE(lr.as_of_date, '+30 days')
GROUP BY o.lead_id, cv.lifetime_value
ORDER BY lifetime_value DESC;


-- 4. Best lead source by SQL-or-better conversion share
-- Assumption: qualified, working and converted statuses
-- represent SQL-or-better leads.

WITH latest_run AS (
    SELECT run_id
    FROM etl_runs
    ORDER BY loaded_at DESC
    LIMIT 1
)
SELECT
    source,
    COUNT(*) AS total_leads,
    SUM(
        CASE
            WHEN LOWER(lead_status)
                IN ('qualified', 'working', 'converted')
            THEN 1
            ELSE 0
        END
    ) AS sql_or_better_leads,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN LOWER(lead_status)
                    IN ('qualified', 'working', 'converted')
                THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS conversion_share_percent
FROM leads
WHERE run_id = (SELECT run_id FROM latest_run)
GROUP BY source
ORDER BY conversion_share_percent DESC;


-- 5. High-severity unresolved tickets ranked by customer value
-- Customer value = historical orders + Closed Won opportunities.

WITH latest_run AS (
    SELECT run_id
    FROM etl_runs
    ORDER BY loaded_at DESC
    LIMIT 1
),
order_value AS (
    SELECT lead_id, SUM(amount) AS total_order_value
    FROM orders
    WHERE run_id = (SELECT run_id FROM latest_run)
    GROUP BY lead_id
),
won_value AS (
    SELECT lead_id, SUM(amount) AS total_won_value
    FROM opportunities
    WHERE run_id = (SELECT run_id FROM latest_run)
      AND LOWER(stage) = 'closed won'
    GROUP BY lead_id
),
high_priority_tickets AS (
    SELECT *
    FROM tickets
    WHERE run_id = (SELECT run_id FROM latest_run)
      AND LOWER(severity) = 'high'
      AND LOWER(status) IN ('open', 'pending', 'escalated')
)
SELECT
    t.ticket_id,
    t.lead_id,
    t.status,
    t.severity,
    COALESCE(ov.total_order_value, 0)
        + COALESCE(wv.total_won_value, 0) AS customer_value,
    DENSE_RANK() OVER (
        ORDER BY
            COALESCE(ov.total_order_value, 0)
            + COALESCE(wv.total_won_value, 0) DESC
    ) AS value_rank
FROM high_priority_tickets t
LEFT JOIN order_value ov ON t.lead_id = ov.lead_id
LEFT JOIN won_value wv ON t.lead_id = wv.lead_id
ORDER BY customer_value DESC, t.ticket_id;



-- =========================================================
-- VERIFIED QUERY RESULTS
-- Generated from output/crm_warehouse.db
-- ETL Run ID: 2026-11-16_v1.0
-- =========================================================

-- QUERY 1: Lead count per lifecycle stage
-- New Lead: 98
-- Qualified Lead: 71
-- Existing Customer: 40
-- Opportunity Lost: 14
-- New Customer: 9
-- Support Required: 7
-- Renewal Due: 6
-- Nurture Required: 4

-- QUERY 2: Workload per team and priority
-- Account Management | Low: 40
-- Customer Success | Low: 9
-- Enterprise Sales | High: 3, Low: 16, Medium: 12
-- Inside Sales | High: 12, Low: 108, Medium: 18
-- Marketing Nurture | Low: 4
-- Renewals | Low: 6
-- Service | Low: 7
-- Win-back | Low: 14

-- QUERY 3: Customers in renewal window
-- Lead ID | Contract End Date | Lifetime Value
-- L0139  | 2026-12-15 | 60000
-- L0175  | 2026-11-28 | 60000
-- L0065  | 2026-12-08 | 24000
-- L0093  | 2026-11-23 | 12000
-- L0121  | 2026-11-23 | 12000
-- L0138  | 2026-11-24 | 12000
-- L0066  | 2026-11-22 | 5000
-- L0174  | 2026-11-27 | 5000

-- QUERY 4: Lead source conversion share
-- Paid Search | 34 total | 22 SQL-or-better | 64.71%
-- Referral    | 34 total | 20 SQL-or-better | 58.82%
-- Trade Show  | 34 total | 19 SQL-or-better | 55.88%
-- Webinar     | 34 total | 18 SQL-or-better | 52.94%
-- Website     | 45 total | 22 SQL-or-better | 48.89%
-- Partner     | 36 total | 17 SQL-or-better | 47.22%
-- Outbound    | 32 total | 15 SQL-or-better | 46.88%

-- QUERY 5: High-severity unresolved tickets
-- Ticket ID | Lead ID | Status | Customer Value | Rank
-- T00042 | L0118 | open      | 240000 | 1
-- T00053 | L0139 | escalated | 120000 | 2
-- T00065 | L0175 | open      | 120000 | 2
-- T00079 | L0228 | escalated | 48000  | 3
-- T00049 | L0133 | escalated | 24000  | 4
-- T00017 | L0037 | open      | 10000  | 5
-- T00044 | L0123 | open      | 10000  | 5
