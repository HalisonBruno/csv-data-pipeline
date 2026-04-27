"""
pipeline.py  –  CSV Data Pipeline
==================================
Reads a CSV of addresses, filters, formats, deduplicates,
and exports a clean mailing-ready CSV.
Supports scheduled daily runs via APScheduler.
"""

import csv
import io
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────────────────

REQUIRED_COLUMNS = {"street"}   # minimum required

STREET_ABBR = {
    r"\bstreet\b": "St",   r"\bavenue\b": "Ave",  r"\bboulevard\b": "Blvd",
    r"\broad\b":   "Rd",   r"\bdrive\b":  "Dr",   r"\blane\b":      "Ln",
    r"\bcourt\b":  "Ct",   r"\bplace\b":  "Pl",   r"\bcircle\b":    "Cir",
    r"\bterrace\b":"Ter",  r"\bparkway\b":"Pkwy",  r"\bhighway\b":   "Hwy",
}

US_STATES = {
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID",
    "IL","IN","IA","KS","KY","LA","ME","MD","MA","MI","MN","MS",
    "MO","MT","NE","NV","NH","NJ","NM","NY","NC","ND","OH","OK",
    "OR","PA","RI","SC","SD","TN","TX","UT","VT","VA","WA","WV",
    "WI","WY","DC","PR","GU","VI","AS","MP",
}

ZIP_RE   = re.compile(r"^\d{5}(-\d{4})?$")
PHONE_RE = re.compile(r"[\d\s\-\.\(\)]{7,}")


# ── Data model ─────────────────────────────────────────────────────────────

@dataclass
class Record:
    # raw input
    raw: dict = field(repr=False)

    # normalised fields
    first_name:  str = ""
    last_name:   str = ""
    full_name:   str = ""
    street:      str = ""
    city:        str = ""
    state:       str = ""
    zip_code:    str = ""
    email:       str = ""
    phone:       str = ""

    # pipeline metadata
    kept:        bool = True
    drop_reason: str  = ""
    processed_at: str = ""

    @property
    def mailing_name(self) -> str:
        if self.full_name:
            return self.full_name
        parts = [p for p in [self.first_name, self.last_name] if p]
        return " ".join(parts) or "Resident"

    @property
    def mailing_address(self) -> str:
        parts = [self.street]
        if self.city:  parts.append(self.city)
        if self.state: parts.append(self.state)
        if self.zip_code: parts.append(self.zip_code)
        return ", ".join(parts)

    def to_output_dict(self) -> dict:
        return {
            "Full Name":        self.mailing_name,
            "Street":           self.street,
            "City":             self.city,
            "State":            self.state,
            "ZIP":              self.zip_code,
            "Mailing Address":  self.mailing_address,
            "Email":            self.email,
            "Phone":            self.phone,
            "Processed At":     self.processed_at,
        }

    def to_full_dict(self) -> dict:
        d = self.to_output_dict()
        d["Kept"]        = self.kept
        d["Drop Reason"] = self.drop_reason
        return d


# ── Helpers ────────────────────────────────────────────────────────────────

def _clean_street(s: str) -> str:
    s = " ".join(s.split()).title()
    for pat, abbr in STREET_ABBR.items():
        s = re.sub(pat, abbr, s, flags=re.IGNORECASE)
    return s

def _clean_name(s: str) -> str:
    return " ".join(s.split()).title()

def _clean_state(s: str) -> str:
    return s.strip().upper()

def _clean_zip(s: str) -> str:
    return s.strip()

def _find_col(row: dict, *candidates) -> str:
    """Case-insensitive column lookup with aliases."""
    lower = {k.lower().strip(): v for k, v in row.items()}
    for c in candidates:
        if c.lower() in lower:
            return lower[c.lower()].strip()
    return ""


# ── Pipeline ───────────────────────────────────────────────────────────────

class CSVPipeline:
    """
    Full pipeline:
      1. Parse CSV
      2. Map columns
      3. Clean & normalise
      4. Filter (state, ZIP, duplicates)
      5. Export mailing-ready CSV
    """

    def __init__(
        self,
        state_filter:    Optional[str] = None,
        require_zip:     bool = False,
        require_name:    bool = False,
        deduplicate:     bool = True,
    ):
        self.state_filter = state_filter.upper() if state_filter else None
        self.require_zip  = require_zip
        self.require_name = require_name
        self.deduplicate  = deduplicate

    # ── Step 1: parse ───────────────────────────────────────────────────────

    def parse_csv(self, source) -> list[dict]:
        """Accept file path (str/Path) or raw CSV string."""
        # Only treat as path if it's short enough and the file actually exists
        if isinstance(source, Path) or (isinstance(source, str) and len(source) < 512):
            try:
                p = Path(source)
                if p.exists() and p.is_file():
                    with open(p, newline="", encoding="utf-8-sig") as f:
                        return list(csv.DictReader(f))
            except (OSError, ValueError):
                pass
        # treat as raw CSV string
        return list(csv.DictReader(io.StringIO(source)))

    # ── Step 2: map & clean ─────────────────────────────────────────────────

    def _map_record(self, raw: dict) -> Record:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        r = Record(raw=raw, processed_at=now)

        r.first_name = _clean_name(_find_col(raw, "first_name", "first name", "firstname", "fname"))
        r.last_name  = _clean_name(_find_col(raw, "last_name",  "last name",  "lastname",  "lname"))
        r.full_name  = _clean_name(_find_col(raw, "full_name",  "full name",  "name", "owner", "owner name"))
        r.street     = _clean_street(_find_col(raw, "street", "address", "street_address", "addr"))
        r.city       = _clean_name(_find_col(raw, "city", "town"))
        r.state      = _clean_state(_find_col(raw, "state", "st", "state_code"))
        r.zip_code   = _clean_zip(_find_col(raw, "zip", "zip_code", "zipcode", "postal", "postal_code"))
        r.email      = _find_col(raw, "email", "email_address").lower().strip()
        r.phone      = _find_col(raw, "phone", "phone_number", "tel", "telephone")

        return r

    # ── Step 3: filter ──────────────────────────────────────────────────────

    def _filter(self, records: list[Record]) -> list[Record]:
        seen: set[str] = set()

        for r in records:
            if not r.street:
                r.kept = False; r.drop_reason = "Missing street"; continue

            if self.state_filter and r.state and r.state != self.state_filter:
                r.kept = False; r.drop_reason = f"State '{r.state}' filtered out"; continue

            if r.state and r.state not in US_STATES:
                r.kept = False; r.drop_reason = f"Unknown state '{r.state}'"; continue

            if self.require_zip and not ZIP_RE.match(r.zip_code):
                r.kept = False; r.drop_reason = "Missing or invalid ZIP"; continue

            if self.require_name and not r.mailing_name.strip():
                r.kept = False; r.drop_reason = "Missing name"; continue

            if self.deduplicate:
                key = r.mailing_address.lower()
                if key in seen:
                    r.kept = False; r.drop_reason = "Duplicate"; continue
                seen.add(key)

        return records

    # ── Step 4: export ──────────────────────────────────────────────────────

    def export_csv(self, records: list[Record], path: str) -> Path:
        kept = [r for r in records if r.kept]
        out  = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)

        fields = ["Full Name", "Street", "City", "State", "ZIP",
                  "Mailing Address", "Email", "Phone", "Processed At"]

        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(r.to_output_dict() for r in kept)

        log.info("Exported %d records → %s", len(kept), out)
        return out

    # ── Main run ────────────────────────────────────────────────────────────

    def run(self, source, output_path: Optional[str] = None) -> dict:
        log.info("Pipeline started")

        rows    = self.parse_csv(source)
        records = [self._map_record(row) for row in rows]
        records = self._filter(records)

        kept    = [r for r in records if r.kept]
        dropped = [r for r in records if not r.kept]

        drop_reasons: dict[str, int] = {}
        for r in dropped:
            drop_reasons[r.drop_reason] = drop_reasons.get(r.drop_reason, 0) + 1

        out_path = None
        if output_path:
            out_path = self.export_csv(records, output_path)

        result = {
            "records":      records,
            "total":        len(records),
            "kept":         len(kept),
            "dropped":      len(dropped),
            "drop_reasons": drop_reasons,
            "output_path":  str(out_path) if out_path else None,
            "run_at":       datetime.now().isoformat(),
        }

        log.info(
            "Pipeline done — total=%d kept=%d dropped=%d",
            result["total"], result["kept"], result["dropped"],
        )
        return result


# ── Scheduler ──────────────────────────────────────────────────────────────

class PipelineScheduler:
    """
    Schedule the pipeline to run automatically every day.
    Usage:
        scheduler = PipelineScheduler(input_path="input.csv",
                                      output_dir="output/",
                                      run_time="06:00")
        scheduler.start()
    """

    def __init__(
        self,
        input_path:  str,
        output_dir:  str = "output",
        run_time:    str = "06:00",
        state_filter: Optional[str] = None,
    ):
        self.input_path   = input_path
        self.output_dir   = output_dir
        self.run_time     = run_time
        self.state_filter = state_filter
        self._scheduler   = None

    def _run_job(self):
        timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(Path(self.output_dir) / f"mailing_{timestamp}.csv")
        pipeline    = CSVPipeline(state_filter=self.state_filter, deduplicate=True)
        pipeline.run(self.input_path, output_path)

    def start(self):
        try:
            from apscheduler.schedulers.blocking import BlockingScheduler
            from apscheduler.triggers.cron import CronTrigger
        except ImportError:
            log.error("APScheduler not installed. Run: pip install apscheduler")
            return

        hour, minute = map(int, self.run_time.split(":"))
        self._scheduler = BlockingScheduler()
        self._scheduler.add_job(
            self._run_job,
            trigger=CronTrigger(hour=hour, minute=minute),
            id="daily_pipeline",
            name=f"CSV Pipeline — daily at {self.run_time}",
        )

        log.info("Scheduler started — pipeline runs daily at %s", self.run_time)
        log.info("Press Ctrl+C to stop")

        try:
            self._scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            log.info("Scheduler stopped")
