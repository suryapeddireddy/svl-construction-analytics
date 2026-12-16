-- QUERY 1: Project Cost and Budget Variance
-- Compares each project's estimated budget with material and labor spend.
WITH material_spend AS (
    SELECT
        project_id,
        SUM(quantity * actual_rate_inr) AS material_spend_inr
    FROM material_purchases
    GROUP BY project_id
),
labor_spend AS (
    SELECT
        project_id,
        SUM(weekly_labor_cost_inr) AS labor_spend_inr
    FROM site_progress_logs
    GROUP BY project_id
)
SELECT
    p.project_id,
    p.project_name,
    p.estimated_budget_inr,
    ROUND(COALESCE(ms.material_spend_inr, 0), 2) AS material_spend_inr,
    ROUND(COALESCE(ls.labor_spend_inr, 0), 2) AS labor_spend_inr,
    ROUND(COALESCE(ms.material_spend_inr, 0)
        + COALESCE(ls.labor_spend_inr, 0), 2) AS actual_spend_inr,
    ROUND((COALESCE(ms.material_spend_inr, 0)
        + COALESCE(ls.labor_spend_inr, 0))
        - p.estimated_budget_inr, 2) AS variance_inr,
    ROUND(
        ((COALESCE(ms.material_spend_inr, 0)
            + COALESCE(ls.labor_spend_inr, 0))
            - p.estimated_budget_inr) * 100.0
        / NULLIF(p.estimated_budget_inr, 0),
        2
    ) AS variance_pct
FROM projects AS p
LEFT JOIN material_spend AS ms ON ms.project_id = p.project_id
LEFT JOIN labor_spend AS ls ON ls.project_id = p.project_id
ORDER BY variance_inr DESC;

-- QUERY 2: Material Rate Inflation and BOQ Overrun
-- Normalizes material names and compares BOQ baseline to actual purchase spend.
SELECT
    LOWER(TRIM(material_name)) AS material_name,
    ROUND(SUM(quantity * boq_rate_inr), 2) AS total_boq_baseline_spend_inr,
    ROUND(SUM(quantity * actual_rate_inr), 2) AS total_actual_spend_inr,
    ROUND(SUM(cost_variance_inr), 2) AS extra_cost_inr,
    ROUND(AVG(
        CASE
            WHEN boq_rate_inr = 0 THEN 0
            ELSE (actual_rate_inr - boq_rate_inr) * 100.0 / boq_rate_inr
        END
    ), 2) AS avg_rate_variance_pct
FROM material_purchases
GROUP BY LOWER(TRIM(material_name))
ORDER BY extra_cost_inr DESC;

-- QUERY 3: Vendor Reliability Scorecard
-- Lower delay and lower rate variance indicate stronger supplier reliability.
WITH vendor_metrics AS (
    SELECT
        v.vendor_id,
        v.vendor_name,
        AVG(mp.delivery_delay_days) AS avg_delivery_delay_days,
        AVG(
            CASE
                WHEN mp.boq_rate_inr = 0 THEN 0
                ELSE (mp.actual_rate_inr - mp.boq_rate_inr)
                    * 100.0 / mp.boq_rate_inr
            END
        ) AS avg_rate_variance_pct,
        SUM(mp.quantity * mp.actual_rate_inr) AS total_order_value_inr
    FROM vendors AS v
    JOIN material_purchases AS mp ON mp.vendor_id = v.vendor_id
    GROUP BY v.vendor_id, v.vendor_name
)
SELECT
    vendor_id,
    vendor_name,
    ROUND(avg_delivery_delay_days, 2) AS avg_delivery_delay_days,
    ROUND(avg_rate_variance_pct, 2) AS avg_rate_variance_pct,
    ROUND(total_order_value_inr, 2) AS total_order_value_inr,
    RANK() OVER (
        ORDER BY avg_delivery_delay_days ASC, avg_rate_variance_pct ASC
    ) AS reliability_rank
FROM vendor_metrics
ORDER BY reliability_rank, vendor_name;

-- QUERY 4: Monthly Cash Outflow and Cumulative Spend
-- Uses a window function to accumulate material spend by purchase month.
WITH monthly_spend AS (
    SELECT
        STRFTIME('%Y-%m', purchase_date) AS month,
        SUM(quantity * actual_rate_inr) AS monthly_material_spend_inr
    FROM material_purchases
    GROUP BY STRFTIME('%Y-%m', purchase_date)
)
SELECT
    month,
    ROUND(monthly_material_spend_inr, 2) AS monthly_material_spend_inr,
    ROUND(
        SUM(monthly_material_spend_inr) OVER (
            ORDER BY month
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ),
        2
    ) AS cumulative_spend_inr
FROM monthly_spend
ORDER BY month;
