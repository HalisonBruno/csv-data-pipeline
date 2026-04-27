"""
tests.py  –  CSV Data Pipeline
Run:  python tests.py
"""

import unittest
import textwrap
from pipeline import CSVPipeline, _clean_street, _clean_name


SAMPLE_CSV = textwrap.dedent("""\
    first_name,last_name,street,city,state,zip,email
    John,Smith,742 Evergreen Terrace,Springfield,IL,62704,john@example.com
    Maria,Garcia,1600 Pennsylvania Avenue,Washington,DC,20500,maria@example.com
    John,Smith,742 Evergreen Terrace,Springfield,IL,62704,john2@example.com
    Anna,Lee,,Austin,TX,78701,anna@example.com
    Carlos,Reyes,99 Harbor Drive,Sydney,NS,2000,carlos@example.com
    Emily,Chen,1600 Amphitheatre Pkwy,Mountain View,CA,94043,emily@example.com
""")


class TestHelpers(unittest.TestCase):

    def test_clean_street_title_case(self):
        self.assertEqual(_clean_street("123 MAIN STREET"), "123 Main St")

    def test_clean_street_abbreviation(self):
        self.assertIn("Ave", _clean_street("456 Oak Avenue"))

    def test_clean_name(self):
        self.assertEqual(_clean_name("JOHN SMITH"), "John Smith")


class TestPipeline(unittest.TestCase):

    def setUp(self):
        self.p = CSVPipeline(deduplicate=True)

    def test_total_count(self):
        r = self.p.run(SAMPLE_CSV)
        self.assertEqual(r["total"], 6)

    def test_kept_count(self):
        r = self.p.run(SAMPLE_CSV)
        self.assertEqual(r["kept"], 3)

    def test_duplicate_detected(self):
        r = self.p.run(SAMPLE_CSV)
        self.assertIn("Duplicate", r["drop_reasons"])

    def test_missing_street_dropped(self):
        r = self.p.run(SAMPLE_CSV)
        self.assertIn("Missing street", r["drop_reasons"])

    def test_unknown_state_dropped(self):
        r = self.p.run(SAMPLE_CSV)
        reasons = " ".join(r["drop_reasons"].keys())
        self.assertIn("Unknown state", reasons)

    def test_state_filter(self):
        p = CSVPipeline(state_filter="CA", deduplicate=True)
        r = p.run(SAMPLE_CSV)
        self.assertEqual(r["kept"], 1)

    def test_no_dedup(self):
        p = CSVPipeline(deduplicate=False)
        r = p.run(SAMPLE_CSV)
        # John Smith kept twice
        self.assertGreater(r["kept"], self.p.run(SAMPLE_CSV)["kept"])

    def test_require_zip(self):
        csv_no_zip = "street,city,state,zip\n123 Main St,Austin,TX,\n456 Oak Ave,Dallas,TX,75201\n"
        p = CSVPipeline(require_zip=True)
        r = p.run(csv_no_zip)
        self.assertEqual(r["kept"], 1)

    def test_output_csv(self):
        import tempfile, os, csv as _csv
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w") as f:
            out = f.name
        self.p.run(SAMPLE_CSV, output_path=out)
        with open(out, newline="") as f:
            rows = list(_csv.DictReader(f))
        os.unlink(out)
        self.assertEqual(len(rows), 3)
        self.assertIn("Full Name", rows[0])

    def test_mailing_name_fallback(self):
        csv_no_name = "street,city,state,zip\n123 Main St,Austin,TX,78701\n"
        p = CSVPipeline()
        r = p.run(csv_no_name)
        self.assertEqual(r["records"][0].mailing_name, "Resident")


if __name__ == "__main__":
    unittest.main(verbosity=2)
