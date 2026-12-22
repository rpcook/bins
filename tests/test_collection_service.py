import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import requests

from collection_service import CollectionRetrievalError, CollectionRetrievalService


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "north-herts-example.html"


class CollectionRetrievalServiceTests(unittest.TestCase):
    def setUp(self):
        self.html = FIXTURE_PATH.read_text(encoding="utf-8")

    def test_retrieves_and_parses_real_council_fixture(self):
        fetch_html = Mock(return_value=self.html)
        service = CollectionRetrievalService(fetch_html=fetch_html)

        result = service.retrieve("example address")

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
        fetch_html.assert_called_once_with("example address")

    def test_empty_or_malformed_html_is_not_an_empty_success(self):
        for html in ("", "<html><body>No collection tables</body></html>"):
            with self.subTest(html=html):
                service = CollectionRetrievalService(fetch_html=Mock(return_value=html))

                with self.assertLogs("collection_service", level="ERROR") as logged:
                    with self.assertRaises(CollectionRetrievalError):
                        service.retrieve("example address")
                self.assertIn("Traceback", "\n".join(logged.output))

    def test_unexpected_date_value_is_reported_as_retrieval_failure(self):
        html = """
        <table>
          <tr><td>Purple lid bin</td></tr>
          <tr><td>Next collection: date unavailable</td></tr>
        </table>
        """
        service = CollectionRetrievalService(fetch_html=Mock(return_value=html))

        with self.assertLogs("collection_service", level="ERROR") as logged:
            with self.assertRaises(CollectionRetrievalError) as raised:
                service.retrieve("example address")

        self.assertIsInstance(raised.exception.__cause__, ValueError)
        self.assertIn("Traceback", "\n".join(logged.output))

    def test_fetch_exception_is_chained_in_retrieval_error(self):
        timeout = requests.Timeout("council request timed out")
        service = CollectionRetrievalService(fetch_html=Mock(side_effect=timeout))

        with self.assertLogs("collection_service", level="ERROR") as logged:
            with self.assertRaises(CollectionRetrievalError) as raised:
                service.retrieve("example address")

        self.assertIs(raised.exception.__cause__, timeout)
        self.assertIn("Traceback", "\n".join(logged.output))


if __name__ == "__main__":
    unittest.main()
