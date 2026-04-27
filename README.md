# ⚙️ csv-data-pipeline

> Filter, format, deduplicate, and export address CSV files into mailing-ready lists — with a web interface, terminal demo, and daily scheduler.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat&logo=flask&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat)

Upload any CSV, configure filters (state, ZIP, name), and download a clean mailing list. Supports automatic daily runs with a built-in scheduler.

---

## 🖥️ Web Interface

![Demo screenshot](screenshot.png)

---

## 🚀 Quick Start

### 1 — Clone and install

```bash
git clone https://github.com/HalisonBruno/csv-data-pipeline.git
cd csv-data-pipeline
pip install -r requirements.txt
```

### 2 — Run the web interface

```bash
python app.py
```

Open **http://localhost:5002**, upload your CSV, set filters, and click **Run Pipeline**.

### 3 — Or run the terminal demo

```bash
python demo.py
```

Creates a sample CSV with 10 records, runs the full pipeline, and saves `output_mailing.csv`.

---

## ⏰ Daily Scheduler

Run the pipeline automatically every day at a set time:

```python
from pipeline import PipelineScheduler

scheduler = PipelineScheduler(
    input_path   = "input.csv",
    output_dir   = "output/",
    run_time     = "06:00",       # 6 AM daily
    state_filter = "CA",          # optional
)
scheduler.start()
```

---

## 🐍 Python API

```python
from pipeline import CSVPipeline

pipeline = CSVPipeline(
    state_filter = "CA",    # optional — filter by state
    require_zip  = True,    # drop records without valid ZIP
    require_name = False,   # drop records without a name
    deduplicate  = True,    # remove duplicate addresses
)

result = pipeline.run("input.csv", output_path="output/mailing.csv")

print(result["total"])    # 10
print(result["kept"])     # 7
print(result["dropped"])  # 3
```

---

## 📋 Accepted CSV Columns

The pipeline auto-detects these column names (case-insensitive):

| Field | Accepted column names |
|-------|-----------------------|
| Street | `street`, `address`, `addr` |
| City | `city`, `town` |
| State | `state`, `st`, `state_code` |
| ZIP | `zip`, `zip_code`, `postal` |
| First name | `first_name`, `firstname`, `fname` |
| Last name | `last_name`, `lastname`, `lname` |
| Full name | `full_name`, `name`, `owner` |
| Email | `email`, `email_address` |
| Phone | `phone`, `tel`, `telephone` |

---

## 🔍 Filter Options

| Option | Description |
|--------|-------------|
| State filter | Keep only records from a specific state (e.g. `CA`) |
| Require ZIP | Drop records with missing or invalid ZIP code |
| Require name | Drop records with no name field |
| Deduplicate | Remove records with the same mailing address |

---

## 🧪 Tests

```bash
python tests.py
```

13 tests, all passing.

---

## 📦 Project Structure

```
csv-data-pipeline/
├── app.py          # Web interface (Flask)
├── pipeline.py     # Core pipeline + scheduler
├── demo.py         # Terminal demo
├── tests.py        # Unit tests
├── requirements.txt
└── README.md
```

---

## License

MIT
