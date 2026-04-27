"""
demo.py  –  CSV Data Pipeline  |  Terminal Demo
Run:  python demo.py
"""

import csv
from pathlib import Path
from pipeline import CSVPipeline


SAMPLE_DATA = [
    # Valid records
    {"first_name": "John",   "last_name": "Smith",   "street": "742 Evergreen Terrace",    "city": "Springfield",   "state": "IL", "zip": "62704", "email": "john@example.com"},
    {"first_name": "Maria",  "last_name": "Garcia",  "street": "1600 Pennsylvania Avenue",  "city": "Washington",    "state": "DC", "zip": "20500", "email": "maria@example.com"},
    {"first_name": "James",  "last_name": "Wilson",  "street": "350 Fifth Avenue",          "city": "New York",      "state": "NY", "zip": "10118", "email": "james@example.com"},
    {"first_name": "Emily",  "last_name": "Chen",    "street": "1600 Amphitheatre Pkwy",    "city": "Mountain View", "state": "CA", "zip": "94043", "email": "emily@example.com"},
    {"first_name": "Robert", "last_name": "Johnson", "street": "500 Oracle Parkway",        "city": "Redwood City",  "state": "CA", "zip": "94065", "email": "rob@example.com"},
    # Duplicate
    {"first_name": "John",   "last_name": "Smith",   "street": "742 Evergreen Terrace",    "city": "Springfield",   "state": "IL", "zip": "62704", "email": "john2@example.com"},
    # Missing street
    {"first_name": "Anna",   "last_name": "Lee",     "street": "",                          "city": "Austin",        "state": "TX", "zip": "78701", "email": "anna@example.com"},
    # Unknown state
    {"first_name": "Carlos", "last_name": "Reyes",   "street": "99 Harbor Drive",           "city": "Sydney",        "state": "NS", "zip": "2000",  "email": "carlos@example.com"},
    # Valid
    {"first_name": "Lisa",   "last_name": "Park",    "street": "1 Microsoft Way",           "city": "Redmond",       "state": "WA", "zip": "98052", "email": "lisa@example.com"},
    {"first_name": "Tom",    "last_name": "Brown",   "street": "410 Terry Avenue North",    "city": "Seattle",       "state": "WA", "zip": "98109", "email": "tom@example.com"},
]


def create_sample_csv(path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SAMPLE_DATA[0].keys())
        writer.writeheader()
        writer.writerows(SAMPLE_DATA)


def print_section(title: str) -> None:
    print(f"\n{'─' * 64}")
    print(f"  {title}")
    print(f"{'─' * 64}")


def run_demo() -> None:
    print("\n" + "=" * 64)
    print("  CSV DATA PIPELINE  –  Terminal Demo")
    print("=" * 64)

    # Step 1: Create sample CSV
    print_section("Step 1 / 3  –  Creating sample CSV")
    sample_path = "sample_input.csv"
    create_sample_csv(sample_path)
    print(f"  ✓  Created: {sample_path}  ({len(SAMPLE_DATA)} rows)")

    # Step 2: Run pipeline (no filter)
    print_section("Step 2 / 3  –  Running pipeline (no state filter)")
    pipeline = CSVPipeline(deduplicate=True)
    result   = pipeline.run(sample_path, output_path="output_mailing.csv")

    # Step 3: Show results
    print_section("Step 3 / 3  –  Results")
    print(f"\n  {'STATUS':<10} {'NAME':<20} {'ADDRESS':<42} {'REASON'}")
    print("  " + "─" * 84)

    for r in result["records"]:
        icon   = "✔" if r.kept else "✘"
        name   = r.mailing_name[:18]
        addr   = r.mailing_address[:40]
        reason = r.drop_reason
        print(f"  {icon} {'kept' if r.kept else 'dropped':<8} {name:<20} {addr:<42} {reason}")

    print(f"""
  ┌──────────────────────────────┐
  │  Total processed : {result['total']:<10}│
  │  Kept            : {result['kept']:<10}│
  │  Dropped         : {result['dropped']:<10}│
  │  Drop reasons    :           │""")

    for reason, count in result["drop_reasons"].items():
        print(f"  │    {reason:<20} ×{count:<5}│")

    print("  └──────────────────────────────┘")

    # State filter demo
    print_section("Bonus  –  State filter: California only")
    ca_pipeline = CSVPipeline(state_filter="CA", deduplicate=True)
    ca_result   = ca_pipeline.run(sample_path)
    ca_kept     = [r for r in ca_result["records"] if r.kept]
    print(f"\n  {len(ca_kept)} California record(s) kept:")
    for r in ca_kept:
        print(f"  ✔  {r.mailing_name:<20}  {r.mailing_address}")

    print(f"\n  ✓  Mailing CSV saved → output_mailing.csv")
    print("\n" + "=" * 64)
    print("  Demo complete. Run  python app.py  for the web interface.")
    print("=" * 64 + "\n")


if __name__ == "__main__":
    run_demo()
