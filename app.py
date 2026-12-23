import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


DB_PATH = Path(__file__).resolve().parent / "db" / "svl_constructions.db"


@st.cache_data
def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        projects = pd.read_sql_query("SELECT * FROM projects", conn)
        purchases = pd.read_sql_query(
            """
            SELECT mp.*, p.project_name
            FROM material_purchases mp
            JOIN projects p ON p.project_id = mp.project_id
            """,
            conn,
        )
        vendors = pd.read_sql_query(
            """
            SELECT mp.*, v.vendor_name, v.category,
                   p.project_name
            FROM material_purchases mp
            JOIN vendors v ON v.vendor_id = mp.vendor_id
            JOIN projects p ON p.project_id = mp.project_id
            """,
            conn,
        )
    return projects, purchases, vendors


st.set_page_config(page_title="SVL Construction Analytics", layout="wide")
st.title("SVL Construction Analytics")

projects, purchases, vendors = load_data()

project_names = ["All Projects"] + sorted(projects["project_name"].dropna().unique())
selected_project = st.sidebar.selectbox("Project", project_names)

if selected_project == "All Projects":
    filtered_projects = projects.copy()
    filtered_purchases = purchases.copy()
    filtered_vendor_purchases = vendors.copy()
else:
    filtered_projects = projects.loc[
        projects["project_name"] == selected_project
    ].copy()
    filtered_purchases = purchases.loc[
        purchases["project_name"] == selected_project
    ].copy()
    filtered_vendor_purchases = vendors.loc[
        vendors["project_name"] == selected_project
    ].copy()

filtered_purchases["actual_spend"] = (
    filtered_purchases["quantity"] * filtered_purchases["actual_rate_inr"]
)

total_budget = float(filtered_projects["estimated_budget_inr"].sum())
total_actual = float(filtered_purchases["actual_spend"].sum())
cost_variance = total_actual - total_budget
average_delivery_delay = float(
    filtered_purchases["delivery_delay_days"].dropna().mean()
    if not filtered_purchases.empty
    else 0
)

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("Total Estimated Budget", f"₹{total_budget:,.0f}")
kpi2.metric("Total Actual Spend", f"₹{total_actual:,.0f}")
kpi3.metric("Overall Cost Variance", f"₹{cost_variance:,.0f}")
kpi4.metric("Average Delivery Delay", f"{average_delivery_delay:.1f} days")

st.subheader("Budget vs. Actual Spend")
budget_vs_actual = (
    filtered_projects[["project_name", "estimated_budget_inr"]]
    .rename(columns={"estimated_budget_inr": "Estimated Budget"})
)
actual_by_project = (
    filtered_purchases.groupby("project_name", as_index=False)["actual_spend"]
    .sum()
    .rename(columns={"actual_spend": "Actual Spend"})
)
budget_vs_actual = budget_vs_actual.merge(
    actual_by_project,
    on="project_name",
    how="left",
).fillna({"Actual Spend": 0})
budget_vs_actual = budget_vs_actual.set_index("project_name")
st.bar_chart(budget_vs_actual)

st.subheader("Vendor Reliability")
if filtered_vendor_purchases.empty:
    vendor_summary = pd.DataFrame(
        columns=[
            "Vendor Name",
            "Category",
            "Avg Delay (days)",
            "Avg Rate Variance (%)",
            "Total Spend",
        ]
    )
else:
    filtered_vendor_purchases["actual_spend"] = (
        filtered_vendor_purchases["quantity"]
        * filtered_vendor_purchases["actual_rate_inr"]
    )
    filtered_vendor_purchases["rate_variance_pct"] = (
        (
            filtered_vendor_purchases["actual_rate_inr"]
            - filtered_vendor_purchases["boq_rate_inr"]
        )
        / filtered_vendor_purchases["boq_rate_inr"].replace(0, pd.NA)
        * 100
    )
    vendor_summary = (
        filtered_vendor_purchases.groupby(
            ["vendor_name", "category"],
            as_index=False,
        )
        .agg(
            **{
                "Avg Delay (days)": ("delivery_delay_days", "mean"),
                "Avg Rate Variance (%)": ("rate_variance_pct", "mean"),
                "Total Spend": ("actual_spend", "sum"),
            }
        )
        .rename(columns={"vendor_name": "Vendor Name", "category": "Category"})
        .sort_values("Total Spend", ascending=False)
    )
    vendor_summary["Avg Delay (days)"] = vendor_summary[
        "Avg Delay (days)"
    ].round(1)
    vendor_summary["Avg Rate Variance (%)"] = vendor_summary[
        "Avg Rate Variance (%)"
    ].round(2)
    vendor_summary["Total Spend"] = vendor_summary["Total Spend"].round(2)

st.dataframe(vendor_summary, use_container_width=True, hide_index=True)

st.subheader("Monthly Material Cash Outflow")
if filtered_purchases.empty:
    monthly_cash_outflow = pd.DataFrame({"Cash Outflow": []})
else:
    purchase_dates = pd.to_datetime(
        filtered_purchases["purchase_date"],
        errors="coerce",
    )
    monthly = pd.DataFrame(
        {
            "Month": purchase_dates.dt.to_period("M").astype("string"),
            "actual_spend": filtered_purchases["actual_spend"],
        }
    ).dropna(subset=["Month"])
    monthly_cash_outflow = (
        monthly.groupby("Month", as_index=True)["actual_spend"]
        .sum()
        .rename("Cash Outflow")
        .sort_index()
        .to_frame()
    )

st.line_chart(monthly_cash_outflow)
