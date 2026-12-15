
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
