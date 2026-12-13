import csv
import random
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECTS_CSV = ROOT / "data" / "raw" / "projects.csv"
VENDORS_CSV = ROOT / "data" / "raw" / "vendors.csv"
OUTPUT_CSV = ROOT / "data" / "raw" / "material_purchases.csv"

MATERIALS = [
    ("TMT Steel", "kg", 68.0, ("V003", "V004")),
    ("River Sand", "cubic meter", 1450.0, ("V005",)),
    ("Cement", "bag", 390.0, ("V001", "V002")),
    ("AAC Blocks", "piece", 72.0, ("V006",)),
    ("Electrical Cables", "meter", 185.0, ("V007", "V008")),
]


def read_csv(path):
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def parse_date(value):
    return date.fromisoformat(value)


def random_date(start, end):
    if end < start:
        return start
    return start + timedelta(days=random.randint(0, (end - start).days))


def round_rate(value):
    return round(value, 2)


def main():
    random.seed(2026)
    projects = read_csv(PROJECTS_CSV)
    vendors = read_csv(VENDORS_CSV)

    vendor_ids = {row["vendor_id"] for row in vendors}
    project_ids = {row["project_id"] for row in projects}

    rows = []
    base_count = 246

    for index in range(1, base_count + 1):
        project = random.choice(projects)
        project_start = parse_date(project["start_date"])
        project_end = parse_date(project["planned_end_date"])
        purchase_date = random_date(project_start, project_end)

        material_name, unit, base_rate, allowed_vendor_ids = random.choice(MATERIALS)
        vendor_id = random.choice(allowed_vendor_ids)
        if vendor_id not in vendor_ids:
            raise ValueError("Vendor ID missing from vendors.csv: " + vendor_id)
        if project["project_id"] not in project_ids:
            raise ValueError("Project ID missing from projects.csv: " + project["project_id"])

        if material_name == "Cement":
            boq_rate = 375.0 if vendor_id == "V002" else 392.0
            base_rate = boq_rate
            quantity = random.choice([random.randint(100, 900), random.randint(100, 900)])
        elif material_name == "TMT Steel":
            boq_rate = 650.0 if vendor_id == "V004" else 668.0
            base_rate = boq_rate
            quantity = random.randint(500, 5000)
        elif material_name == "River Sand":
            boq_rate = base_rate
            quantity = random.randint(20, 160)
        elif material_name == "AAC Blocks":
            boq_rate = base_rate
            quantity = random.randint(500, 4000)
        else:
            boq_rate = base_rate
            quantity = random.randint(100, 1800)

        actual_rate = boq_rate * random.uniform(0.97, 1.04)

        peak_month = purchase_date.month in (5, 6, 7, 8, 9)
        is_spike_candidate = peak_month and material_name in ("TMT Steel", "River Sand")
        if is_spike_candidate and random.random() < 0.10:
            actual_rate = boq_rate * random.uniform(1.08, 1.18)

        if vendor_id in ("V002", "V004"):
            delivery_delay = random.randint(4, 6)
        elif vendor_id in ("V001", "V003"):
            delivery_delay = random.randint(0, 2)
        else:
            delivery_delay = random.randint(0, 5)

        rows.append({
            "purchase_id": f"MPU{index:04d}",
            "project_id": project["project_id"],
            "vendor_id": vendor_id,
            "material_name": material_name,
            "unit": unit,
            "quantity": quantity,
            "boq_rate_inr": round_rate(boq_rate),
            "actual_rate_inr": round_rate(actual_rate),
            "purchase_date": purchase_date.isoformat(),
            "delivery_delay_days": delivery_delay,
        })

    messy_indices = set(random.sample(range(base_count), 12))
    blank_delay_indices = set(random.sample(range(base_count), 12))
    for index in range(base_count):
        if index in messy_indices:
            rows[index]["material_name"] = rows[index]["material_name"].lower()
        if index in blank_delay_indices:
            rows[index]["delivery_delay_days"] = ""

    duplicate_sources = random.sample(rows, 4)
    for offset, source in enumerate(duplicate_sources, start=1):
        duplicate = source.copy()
        duplicate["purchase_id"] = f"MPU{base_count + offset:04d}"
        rows.append(duplicate)

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "purchase_id",
        "project_id",
        "vendor_id",
        "material_name",
        "unit",
        "quantity",
        "boq_rate_inr",
        "actual_rate_inr",
        "purchase_date",
        "delivery_delay_days",
    ]
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} rows in {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
