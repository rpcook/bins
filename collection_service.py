import logging

import scraper
import webparser


logger = logging.getLogger(__name__)


class CollectionRetrievalError(Exception):
    """Raised when collection data cannot be retrieved and parsed completely."""


class CollectionRetrievalService:
    """Retrieve and parse collection dates without application-side effects."""

    def __init__(self, fetch_html=None):
        self._fetch_html = fetch_html or scraper.scrape_bin_date_website

    def retrieve(self, street_address):
        """Return bin names mapped to dates, or raise CollectionRetrievalError.

        Network, response, parser, and date conversion failures are wrapped and
        chained so callers can handle one service-level exception.
        """
        try:
            source = self._fetch_html(street_address)
            if not isinstance(source, str) or not source.strip():
                raise ValueError("The council returned empty or invalid HTML.")

            date_strings = webparser.parse_bin_table_to_dict(source)
            if not date_strings:
                raise ValueError("No collection entries were found in council HTML.")

            dates = webparser.parse_dates(date_strings)
            if len(dates) != len(date_strings):
                raise ValueError("Not all collection dates could be parsed.")
            if not dates:
                raise ValueError("No valid collection dates were found.")
            return dates
        except Exception as exc:
            logger.exception("Failed to retrieve and parse council collection data.")
            raise CollectionRetrievalError(
                f"Could not retrieve collection data: {exc}"
            ) from exc
