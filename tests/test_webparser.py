import unittest
from datetime import date
from pathlib import Path

import webparser


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "collection_table.html"


class ParseBinTableTests(unittest.TestCase):
    def test_extracts_bin_colours_and_next_collection_dates(self):
        source = FIXTURE_PATH.read_text(encoding="utf-8")

        result = webparser.parse_bin_table_to_dict(source)

        self.assertEqual(
            result,
            {
                "brown": "Tuesday 23rd September 2025",
                "blue": "Friday 26th September 2025",
            },
        )

    def test_converts_ordinal_date_strings_to_dates(self):
        result = webparser.parse_dates(
            {
                "brown": "Tuesday 23rd September 2025",
                "blue": "Friday 26th September 2025",
            }
        )

        self.assertEqual(
            result,
            {
                "brown": date(2025, 9, 23),
                "blue": date(2025, 9, 26),
            },
        )


if __name__ == "__main__":
    unittest.main()
