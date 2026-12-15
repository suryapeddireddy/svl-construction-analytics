from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"


def read_csv(filename):
    return pd.read_csv(RAW_DIR / filename)


def write_csv(frame, filename):
    frame.to_csv(CLEANED_DIR / filename, index=False)


def main():
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)

    projects = read_csv("projects.csv")
    vendors = read_csv("vendors.csv")
    purchases = read_csv("material_purchases.csv")
    progress_logs = read_csv("site_progress_logs.csv")

    original_purchase_rows = len(purchases)
    purchases = purchases.drop_duplicates(subset="purchase_id", keep="first")
    duplicates_removed = original_purchase_rows - len(purchases)

    original_names = purchases["material_name"].copy()
    purchases["material_name"] = purchases["material_name"].str.strip().str.title()
    casing_fixed = (original_names.str.strip().str.title() != original_names).sum()

    null_delays = purchases["delivery_delay_days"].isna().sum()
    purchases["delivery_delay_days"] = (
        pd.to_numeric(purchases["delivery_delay_days"], errors="coerce").fillna(0).astype(int)
    )

    purchases["cost_variance_inr"] = (
        purchases["actual_rate_inr"] - purchases["boq_rate_inr"]
    ) * purchases["quantity"]

    invalid_project_purchases = ~purchases["project_id"].isin(projects["project_id"])
    invalid_vendor_purchases = ~purchases["vendor_id"].isin(vendors["vendor_id"])
    invalid_purchase_rows = invalid_project_purchases | invalid_vendor_purchases
    purchases = purchases.loc[~invalid_purchase_rows].copy()

    invalid_progress_rows = ~progress_logs["project_id"].isin(projects["project_id"])
    progress_logs = progress_logs.loc[~invalid_progress_rows].copy()

    write_csv(projects, "projects.csv")
    write_csv(vendors, "vendors.csv")
    write_csv(purchases, "material_purchases.csv")
    write_csv(progress_logs, "site_progress_logs.csv")

    print(
        "Data-quality summary:\n"
        f"  duplicates removed: {duplicates_removed}\n"
        f"  null delivery_delay_days filled: {int(null_delays)}\n"
        f"  material_name casing fixed: {int(casing_fixed)}\n"
        f"  invalid purchase foreign-key rows removed: {int(invalid_purchase_rows.sum())}\n"
        f"  invalid progress project rows removed: {int(invalid_progress_rows.sum())}\n"
        "  final row counts:\n"
        f"    projects.csv: {len(projects)}\n"
        f"    vendors.csv: {len(vendors)}\n"
        f"    material_purchases.csv: {len(purchases)}\n"
        f"    site_progress_logs.csv: {len(progress_logs)}"
    )


if __name__ == "__main__":
    main()
