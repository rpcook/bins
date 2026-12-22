import unittest
from datetime import date
from pathlib import Path

import webparser


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "north-herts-example.html"


class ParseBinTableTests(unittest.TestCase):
    def test_extracts_bin_colours_and_next_collection_dates(self):
        source = FIXTURE_PATH.read_text(encoding="utf-8")

        result = webparser.parse_bin_table_to_dict(source)

        self.assertEqual(
            result,
            {
                "purple": "Thursday 31st December 2026",
                "Brown caddy": "Thursday 31st December 2026",
                "black": "Thursday 07th January 2027",
                "blue": "Wednesday 13th January 2027",
                "brown": "Friday 15th January 2027",
            },
        )

    def test_converts_ordinal_date_strings_to_dates(self):
        result = webparser.parse_dates(
            {
                "purple": "Thursday 31st December 2026",
                "Brown caddy": "Thursday 31st December 2026",
                "black": "Thursday 07th January 2027",
                "blue": "Wednesday 13th January 2027",
                "brown": "Friday 15th January 2027",
            }
        )

        self.assertEqual(
            result,
            {
                "purple": date(2026, 12, 31),
                "Brown caddy": date(2026, 12, 31),
                "black": date(2027, 1, 7),
                "blue": date(2027, 1, 13),
                "brown": date(2027, 1, 15),
            },
        )


if __name__ == "__main__":
    unittest.main()
