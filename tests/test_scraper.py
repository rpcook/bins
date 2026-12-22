import unittest
from unittest.mock import Mock, patch

import requests

import scraper


def make_response(text="", json_data=None):
    response = Mock()
    response.text = text
    response.raise_for_status.return_value = None
    if json_data is not None:
        response.json.return_value = json_data
    return response


class ScraperTests(unittest.TestCase):
    @patch("scraper.requests.Session")
    def test_http_status_failure_is_reported(self, session_factory):
        session = session_factory.return_value
        response = make_response()
        response.raise_for_status.side_effect = requests.HTTPError(
            "503 Service Unavailable"
        )
        session.get.return_value = response

        with self.assertRaisesRegex(scraper.ScraperError, "Council address page"):
            scraper.scrape_bin_date_website("example address")

        session.get.assert_called_once_with(
            "https://waste.nc.north-herts.gov.uk/w/webpage/find-bin-collection-day-input-address",
            timeout=scraper.REQUEST_TIMEOUT,
        )
        session.close.assert_called_once_with()

    @patch("scraper.requests.Session")
    def test_http_status_failure_during_lookup_is_reported(self, session_factory):
        session = session_factory.return_value
        form_html = """
        <form data-submit_destination="/submit">
          <input name="first" value="one">
          <input name="address" value="">
        </form>
        <div class="fragment_presenter_template_edit"
             data-params="{&quot;levels&quot;: &quot;test-levels&quot;}"></div>
        """
        lookup_failure = make_response()
        lookup_failure.raise_for_status.side_effect = requests.HTTPError(
            "503 Service Unavailable"
        )
        session.get.return_value = make_response("webpage_token=abc123")
        session.post.side_effect = [
            make_response("CSRF = 'abcdef", {"data": form_html}),
            lookup_failure,
        ]

        with self.assertRaisesRegex(scraper.ScraperError, "Council address lookup"):
            scraper.scrape_bin_date_website("example address")

    @patch("scraper.requests.Session")
    def test_timeout_is_reported_and_chained(self, session_factory):
        session = session_factory.return_value
        timeout = requests.Timeout("read timed out")
        session.get.side_effect = timeout

        with self.assertRaises(scraper.ScraperError) as raised:
            scraper.scrape_bin_date_website("example address")

        self.assertIs(raised.exception.__cause__, timeout)

    @patch("scraper.requests.Session")
    def test_missing_page_token_is_reported_without_attribute_error(self, session_factory):
        session = session_factory.return_value
        session.get.return_value = make_response("<html>Unexpected page</html>")

        with self.assertRaisesRegex(scraper.ScraperError, "webpage token"):
            scraper.scrape_bin_date_website("example address")

    @patch("scraper.requests.Session")
    def test_missing_bootstrap_data_is_reported(self, session_factory):
        session = session_factory.return_value
        session.get.return_value = make_response("webpage_token=abc123")
        session.post.return_value = make_response(
            "CSRF = 'abcdef",
            {"unexpected": "response"},
        )

        with self.assertRaisesRegex(scraper.ScraperError, "'data'"):
            scraper.scrape_bin_date_website("example address")

    @patch("scraper.requests.Session")
    def test_all_requests_use_timeouts_and_return_details_html(self, session_factory):
        session = session_factory.return_value
        form_html = """
        <form data-submit_destination="/submit">
          <input name="first" value="one">
          <input name="address" value="">
          <input name="last" value="three">
        </form>
        <div class="fragment_presenter_template_edit"
             data-params="{&quot;levels&quot;: &quot;test-levels&quot;}"></div>
        """
        session.get.return_value = make_response(
            "webpage_token=abc123"
        )
        session.post.side_effect = [
            make_response("CSRF = 'abcdef", {"data": form_html}),
            make_response("12345"),
            make_response(json_data={"redirect_url": "/details"}),
            make_response("Details page"),
            make_response(json_data={"data": "<table>Collection data</table>"}),
        ]

        result = scraper.scrape_bin_date_website("example address")

        self.assertEqual(result, "<table>Collection data</table>")
        self.assertEqual(session.get.call_args.kwargs["timeout"], scraper.REQUEST_TIMEOUT)
        self.assertEqual(len(session.post.call_args_list), 5)
        for request_call in session.post.call_args_list:
            self.assertEqual(
                request_call.kwargs["timeout"],
                scraper.REQUEST_TIMEOUT,
            )
        for response in (
            session.get.return_value,
            *session.post.side_effect,
        ):
            response.raise_for_status.assert_called_once_with()
        session.close.assert_called_once_with()

    def test_blank_address_is_rejected(self):
        with self.assertRaisesRegex(scraper.ScraperError, "address"):
            scraper.scrape_bin_date_website("   ")


if __name__ == "__main__":
    unittest.main()
