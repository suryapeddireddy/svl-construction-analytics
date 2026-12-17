import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "db" / "svl_constructions.db"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"


def main():
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
        budget_vs_actual = pd.read_sql_query(
            """
            SELECT
                p.project_name,
                p.estimated_budget_inr,
                COALESCE(material.material_spend, 0) + COALESCE(labor.labor_spend, 0)
                    AS actual_spend_inr
            FROM projects AS p
            LEFT JOIN (
                SELECT
                    project_id,
                    SUM(quantity * actual_rate_inr) AS material_spend
                FROM material_purchases
                GROUP BY project_id
            ) AS material ON material.project_id = p.project_id
            LEFT JOIN (
                SELECT
                    project_id,
                    SUM(weekly_labor_cost_inr) AS labor_spend
                FROM site_progress_logs
                GROUP BY project_id
            ) AS labor ON labor.project_id = p.project_id
            ORDER BY p.project_name
            """,
            connection,
        )

        vendor_scorecard = pd.read_sql_query(
            """
            SELECT
                v.vendor_name,
                AVG(mp.delivery_delay_days) AS avg_delivery_delay_days,
                AVG(
                    CASE
                        WHEN mp.boq_rate_inr <> 0
                        THEN ((mp.actual_rate_inr - mp.boq_rate_inr)
                              / mp.boq_rate_inr) * 100
                        ELSE 0
                    END
                ) AS avg_rate_variance_pct,
                SUM(mp.quantity * mp.actual_rate_inr) AS total_order_value_inr
            FROM material_purchases AS mp
            JOIN vendors AS v ON v.vendor_id = mp.vendor_id
            GROUP BY v.vendor_id, v.vendor_name
            ORDER BY v.vendor_name
            """,
            connection,
        )

        monthly_spend = pd.read_sql_query(
            """
            SELECT
                strftime('%Y-%m', purchase_date) AS month,
                SUM(quantity * actual_rate_inr) AS monthly_material_spend_inr
            FROM material_purchases
            WHERE purchase_date IS NOT NULL
            GROUP BY strftime('%Y-%m', purchase_date)
            ORDER BY month
            """,
            connection,
        )

    # 1. Budget versus actual spend
    max_value = max(
        budget_vs_actual["estimated_budget_inr"].max(),
        budget_vs_actual["actual_spend_inr"].max(),
    )
    use_crores = max_value >= 1e7
    divisor = 1e7 if use_crores else 1e5
    unit = "Crores" if use_crores else "Lakhs"

    fig, ax = plt.subplots(figsize=(12, 7))
    x = range(len(budget_vs_actual))
    width = 0.36
    ax.bar(
        [position - width / 2 for position in x],
        budget_vs_actual["estimated_budget_inr"] / divisor,
        width,
        label="Estimated Budget",
        color="#4C78A8",
    )
    ax.bar(
        [position + width / 2 for position in x],
        budget_vs_actual["actual_spend_inr"] / divisor,
        width,
        label="Actual Spend (Material + Labor)",
        color="#F58518",
    )
    ax.set_title("Budget vs. Actual Spend by Project", fontsize=16, fontweight="bold")
    ax.set_xlabel("Project", fontsize=11)
    ax.set_ylabel(f"Amount (₹ {unit})", fontsize=11)
    ax.set_xticks(list(x))
    ax.set_xticklabels(budget_vs_actual["project_name"], rotation=30, ha="right")
    ax.grid(axis="y", linestyle="--", linewidth=0.7, alpha=0.35)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "01_budget_vs_actual.png", dpi=150)
    plt.close(fig)

    # 2. Vendor scorecard
    fig, ax = plt.subplots(figsize=(11, 7))
    order_values = vendor_scorecard["total_order_value_inr"].fillna(0)
    max_order_value = order_values.max() if len(order_values) else 0
    bubble_sizes = (
        120 + 780 * (order_values / max_order_value)
        if max_order_value > 0
        else pd.Series(120, index=vendor_scorecard.index)
    )

    ax.scatter(
        vendor_scorecard["avg_delivery_delay_days"],
        vendor_scorecard["avg_rate_variance_pct"],
        s=bubble_sizes,
        c="#54A24B",
        alpha=0.75,
        edgecolors="#2F6E34",
        linewidth=0.8,
    )
    for _, row in vendor_scorecard.iterrows():
        ax.annotate(
            row["vendor_name"],
            (
                row["avg_delivery_delay_days"],
                row["avg_rate_variance_pct"],
            ),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=9,
        )

    ax.axhline(0, color="#777777", linewidth=0.8)
    ax.axvline(0, color="#777777", linewidth=0.8)
    ax.set_title("Vendor Performance Scorecard", fontsize=16, fontweight="bold")
    ax.set_xlabel("Average Delivery Delay (days)", fontsize=11)
    ax.set_ylabel("Average Rate Variance (%)", fontsize=11)
    ax.grid(linestyle="--", linewidth=0.7, alpha=0.35)
    bubble_proxy = ax.scatter([], [], s=300, c="#54A24B", alpha=0.75,
                              edgecolors="#2F6E34", linewidth=0.8)
    ax.legend(
        [bubble_proxy],
        ["Bubble size: total order value"],
        loc="best",
        frameon=False,
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "02_vendor_scorecard.png", dpi=150)
    plt.close(fig)

    # 3. Monthly material spend and cumulative spend
    monthly_spend["month_date"] = pd.to_datetime(monthly_spend["month"], format="%Y-%m")
    monthly_spend["cumulative_spend_inr"] = (
        monthly_spend["monthly_material_spend_inr"].cumsum()
    )

    monthly_lakhs = monthly_spend["monthly_material_spend_inr"] / 1e5
    cumulative_lakhs = monthly_spend["cumulative_spend_inr"] / 1e5

    fig, ax = plt.subplots(figsize=(12, 7))
    ax.fill_between(
        monthly_spend["month_date"],
        monthly_lakhs,
        color="#72B7B2",
        alpha=0.38,
        label="Monthly Material Cash Outflow",
    )
    ax.plot(
        monthly_spend["month_date"],
        monthly_lakhs,
        color="#2A7F78",
        linewidth=2,
    )

    ax_cumulative = ax.twinx()
    ax_cumulative.plot(
        monthly_spend["month_date"],
        cumulative_lakhs,
        color="#E45756",
        linewidth=2.5,
        marker="o",
        markersize=4,
        label="Cumulative Spend",
    )

    ax.set_title("Monthly Material Spend Trend", fontsize=16, fontweight="bold")
    ax.set_xlabel("Month", fontsize=11)
    ax.set_ylabel("Monthly Cash Outflow (₹ Lakhs)", fontsize=11)
    ax_cumulative.set_ylabel("Cumulative Spend (₹ Lakhs)", fontsize=11)
    ax.grid(axis="y", linestyle="--", linewidth=0.7, alpha=0.35)

    lines, labels = ax.get_legend_handles_labels()
    cumulative_lines, cumulative_labels = ax_cumulative.get_legend_handles_labels()
    ax.legend(
        lines + cumulative_lines,
        labels + cumulative_labels,
        loc="upper left",
        frameon=False,
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "03_monthly_spend_trend.png", dpi=150)
    plt.close(fig)

    print("Saved charts:")
    for filename in (
        "01_budget_vs_actual.png",
        "02_vendor_scorecard.png",
        "03_monthly_spend_trend.png",
    ):
        print(FIGURES_DIR / filename)


if __name__ == "__main__":
    main()
