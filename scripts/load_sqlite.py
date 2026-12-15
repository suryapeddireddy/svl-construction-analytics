import csv
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"
DB_DIR = PROJECT_ROOT / "db"
DB_PATH = DB_DIR / "svl_constructions.db"


def read_rows(filename):
    with (CLEANED_DIR / filename).open("r", newline="", encoding="utf-8") as csv_file:
        yield from csv.DictReader(csv_file)


def main():
    DB_DIR.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("PRAGMA foreign_keys = ON;")

        connection.executescript(
            """
            DROP TABLE IF EXISTS site_progress_logs;
            DROP TABLE IF EXISTS material_purchases;
            DROP TABLE IF EXISTS vendors;
            DROP TABLE IF EXISTS projects;

            CREATE TABLE projects (
                project_id TEXT PRIMARY KEY,
                project_name TEXT NOT NULL,
                location TEXT NOT NULL,
                project_type TEXT NOT NULL,
                contract_value_inr INTEGER NOT NULL,
                estimated_budget_inr INTEGER NOT NULL,
                start_date TEXT NOT NULL,
                planned_end_date TEXT NOT NULL,
                status TEXT NOT NULL
            );

            CREATE TABLE vendors (
                vendor_id TEXT PRIMARY KEY,
                vendor_name TEXT NOT NULL,
                category TEXT NOT NULL,
                city TEXT NOT NULL,
                credit_days INTEGER NOT NULL
            );

            CREATE TABLE material_purchases (
                purchase_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                vendor_id TEXT NOT NULL,
                material_name TEXT NOT NULL,
                unit TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                boq_rate_inr REAL NOT NULL,
                actual_rate_inr REAL NOT NULL,
                purchase_date TEXT NOT NULL,
                delivery_delay_days INTEGER NOT NULL,
                cost_variance_inr REAL NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(project_id),
                FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id)
            );

            CREATE TABLE site_progress_logs (
                log_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                stage TEXT NOT NULL,
                week_date TEXT NOT NULL,
                planned_completion_pct INTEGER NOT NULL,
                actual_completion_pct INTEGER NOT NULL,
                weekly_labor_cost_inr INTEGER NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(project_id)
            );

            CREATE INDEX idx_projects_project_id ON projects(project_id);
            CREATE INDEX idx_vendors_vendor_id ON vendors(vendor_id);
            CREATE INDEX idx_purchases_project_id ON material_purchases(project_id);
            CREATE INDEX idx_purchases_vendor_id ON material_purchases(vendor_id);
            CREATE INDEX idx_purchases_purchase_date ON material_purchases(purchase_date);
            CREATE INDEX idx_progress_project_id ON site_progress_logs(project_id);
            """
        )

        connection.executemany(
            """
            INSERT INTO projects (
                project_id, project_name, location, project_type,
                contract_value_inr, estimated_budget_inr, start_date,
                planned_end_date, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                (
                    row["project_id"],
                    row["project_name"],
                    row["location"],
                    row["project_type"],
                    int(row["contract_value_inr"]),
                    int(row["estimated_budget_inr"]),
                    row["start_date"],
                    row["planned_end_date"],
                    row["status"],
                )
                for row in read_rows("projects.csv")
            ),
        )

        connection.executemany(
            """
            INSERT INTO vendors (
                vendor_id, vendor_name, category, city, credit_days
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                (
                    row["vendor_id"],
                    row["vendor_name"],
                    row["category"],
                    row["city"],
                    int(row["credit_days"]),
                )
                for row in read_rows("vendors.csv")
            ),
        )

        connection.executemany(
            """
            INSERT INTO material_purchases (
                purchase_id, project_id, vendor_id, material_name, unit,
                quantity, boq_rate_inr, actual_rate_inr, purchase_date,
                delivery_delay_days, cost_variance_inr
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                (
                    row["purchase_id"],
                    row["project_id"],
                    row["vendor_id"],
                    row["material_name"],
                    row["unit"],
                    int(row["quantity"]),
                    float(row["boq_rate_inr"]),
                    float(row["actual_rate_inr"]),
                    row["purchase_date"],
                    int(row["delivery_delay_days"]),
                    float(row["cost_variance_inr"]),
                )
                for row in read_rows("material_purchases.csv")
            ),
        )

        connection.executemany(
            """
            INSERT INTO site_progress_logs (
                log_id, project_id, stage, week_date,
                planned_completion_pct, actual_completion_pct,
                weekly_labor_cost_inr
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                (
                    row["log_id"],
                    row["project_id"],
                    row["stage"],
                    row["week_date"],
                    int(row["planned_completion_pct"]),
                    int(row["actual_completion_pct"]),
                    int(row["weekly_labor_cost_inr"]),
                )
                for row in read_rows("site_progress_logs.csv")
            ),
        )

        table_names = (
            "projects",
            "vendors",
            "material_purchases",
            "site_progress_logs",
        )
        print("SQLite row count verification")
        print(f"{'Table':<22} {'Rows':>8}")
        print("-" * 31)
        for table_name in table_names:
            row_count = connection.execute(
                f'SELECT COUNT(*) FROM "{table_name}"'
            ).fetchone()[0]
            print(f"{table_name:<22} {row_count:>8}")


if __name__ == "__main__":
    main()
