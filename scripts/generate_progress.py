import csv
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECTS_CSV = ROOT / "data" / "raw" / "projects.csv"
OUTPUT_CSV = ROOT / "data" / "raw" / "site_progress_logs.csv"

STAGES = [
    ("Excavation", 0, 10),
    ("Foundation", 10, 25),
    ("RCC Framing", 25, 50),
    ("Masonry", 50, 75),
    ("Plastering", 75, 90),
    ("Finishing", 90, 100),
]

BASE_LABOR_COST = {
    "Excavation": 125000,
    "Foundation": 145000,
    "RCC Framing": 220000,
    "Masonry": 175000,
    "Plastering": 135000,
    "Finishing": 155000,
}


def read_csv(path):
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def parse_date(value):
    return date.fromisoformat(value)


def main():
    projects = read_csv(PROJECTS_CSV)
    project_ids = {row["project_id"] for row in projects}

    rows = []
    log_number = 1

    for project in projects:
        project_id = project["project_id"]
        if project_id not in project_ids:
            raise ValueError("Project ID missing from projects.csv: " + project_id)

        start_date = parse_date(project["start_date"])
        planned_end = parse_date(project["planned_end_date"])

        for stage_index, (stage, stage_start, stage_end) in enumerate(STAGES):
            for week_in_stage in range(4):
                week_index = stage_index * 4 + week_in_stage
                week_date = start_date + timedelta(weeks=week_index)
                if week_date > planned_end:
                    week_date = planned_end

                progress_fraction = (week_in_stage + 1) / 4
                planned_completion = round(
                    stage_start + (stage_end - stage_start) * progress_fraction
                )

                if project_id == "P003":
                    actual_completion = planned_completion
                elif project_id == "P004" and stage in ("RCC Framing", "Masonry"):
                    lag = 8 if week_in_stage > 0 else 5
                    actual_completion = max(0, planned_completion - lag)
                else:
                    actual_completion = planned_completion

                labor_cost = BASE_LABOR_COST[stage]
                if project_id == "P004" and stage in ("RCC Framing", "Masonry"):
                    labor_cost = round(labor_cost * 1.35)

                rows.append({
                    "log_id": f"SLP{log_number:04d}",
                    "project_id": project_id,
                    "stage": stage,
                    "week_date": week_date.isoformat(),
                    "planned_completion_pct": planned_completion,
                    "actual_completion_pct": actual_completion,
                    "weekly_labor_cost_inr": labor_cost,
                })
                log_number += 1

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "log_id",
        "project_id",
        "stage",
        "week_date",
        "planned_completion_pct",
        "actual_completion_pct",
        "weekly_labor_cost_inr",
    ]
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} rows in {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
