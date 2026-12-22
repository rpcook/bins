import html
import json
import re

import requests
from bs4 import BeautifulSoup


REQUEST_TIMEOUT = (5, 15)


class ScraperError(Exception):
    """Raised when the council website response is missing expected data."""


def _request(session, method, url, stage, **kwargs):
    try:
        response = getattr(session, method)(
            url,
            timeout=REQUEST_TIMEOUT,
            **kwargs,
        )
        if response is None:
            raise ScraperError(f"{stage} returned no response.")
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ScraperError(f"{stage} request failed: {exc}") from exc

    return response


def _response_text(response, stage):
    text = getattr(response, "text", None)
    if not isinstance(text, str) or not text.strip():
        raise ScraperError(f"{stage} returned an empty or invalid response.")
    return text


def _response_data(response, key, stage):
    try:
        payload = response.json()
    except ValueError as exc:
        raise ScraperError(f"{stage} returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise ScraperError(f"{stage} JSON response was not an object.")

    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ScraperError(f"{stage} JSON response did not contain {key!r}.")
    return value


def _require_match(pattern, text, description):
    match = re.search(pattern, text)
    if match is None:
        raise ScraperError(f"Council response did not contain {description}.")
    return match.group(1)


def scrape_bin_date_website(street_address):
    """Return the council's collection-details HTML for an address.

    Raises ScraperError when the address is invalid or the council response
    cannot be used. Network errors are retained as the chained cause.
    """
    if not isinstance(street_address, str) or not street_address.strip():
        raise ScraperError("A non-empty street address is required.")

    session = requests.Session()
    try:
        url_stem = "https://waste.nc.north-herts.gov.uk"
        input_url = "/w/webpage/find-bin-collection-day-input-address"

        initial_response = _request(
            session,
            "get",
            url_stem + input_url,
            "Council address page",
        )
        webpage_token = _require_match(
            r"webpage_token=([a-f0-9]+)",
            _response_text(initial_response, "Council address page"),
            "a webpage token",
        )

        headers = {"X-Requested-With": "XMLHttpRequest"}
        payload = {
            "_dummy": "1",
            "_session_storage": '{"_global":{"destination_stack":["w/webpage/find-bin-collection-day-input-address"]}}',
            "_update_page_content_request": "1",
        }
        bootstrap_response = _request(
            session,
            "post",
            url_stem + input_url,
            "Council form bootstrap",
            data=payload,
            headers=headers,
        )
        csrf = _require_match(
            r"CSRF = \'([a-fA-F0-9]+)",
            _response_text(bootstrap_response, "Council form bootstrap"),
            "a CSRF token",
        )

        form_html = _response_data(
            bootstrap_response,
            "data",
            "Council form bootstrap",
        )
        soup = BeautifulSoup(form_html, "html.parser")
        form_data = {}
        for input_element in soup.find_all("input"):
            name = input_element.get("name")
            if name:
                form_data[name] = input_element.get("value", "")

        fragment = soup.find("div", class_="fragment_presenter_template_edit")
        raw_data_params = fragment.get("data-params") if fragment else None
        if not isinstance(raw_data_params, str) or not raw_data_params.strip():
            raise ScraperError("Council form did not contain lookup parameters.")
        try:
            lookup_parameters = json.loads(html.unescape(raw_data_params))
        except ValueError as exc:
            raise ScraperError("Council form contained invalid lookup parameters.") from exc
        levels = lookup_parameters.get("levels") if isinstance(lookup_parameters, dict) else None
        if levels is None:
            raise ScraperError("Council form did not contain lookup levels.")
        if len(form_data) < 2:
            raise ScraperError("Council form did not contain the expected input fields.")

        autocomplete_url = "/w/ajax"
        params = {
            "webpage_subpage_id": "PAG0000732GBNLM1",
            "webpage_token": webpage_token,
            "ajax_action": "html_get_type_ahead_results",
        }
        ajax_headers = {
            "Accept": "text/html, */*; q=0.01",
            "Accept-Language": "en-GB,en-US;q=0.9,en;q=0.8,vi;q=0.7",
            "Connection": "keep-alive",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Origin": url_stem,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36",
            "X-Requested-With": "XMLHttpRequest",
        }
        autocomplete_data = {
            "levels": levels,
            "search_string": street_address.rstrip("\n"),
            "display_limit": "75",
            "presenter_settings[records_limit]": "75",
            "presenter_settings[load_more_records_label]": "Click here to load more addresses",
            "presenter_settings[min_characters]": "3",
            "presenter_settings[exact_match_first]": "0",
            "settings[message_offline_mode_unique_lookup]": "",
            "settings[wrapper]": "16",
            "settings[presenter]": "73",
            "settings[remember_last_value]": "0",
            "settings[label]": "Search for an address. For example, 123 Test Road, or SG6 3JF. Postcodes must contain a space.",
            "settings[hint]": "",
            "settings[required]": "1",
            "settings[omit_if_blank]": "0",
            "settings[title_field_path]": ":PRO0000228GBLLP1",
            "settings[lookup_field_path]": ":CMP0000243GBNLM1",
            "settings[lookup_comparator]": "17",
            "settings[order_field_path]": ":CMP0000211GBNLM1",
            "settings[order_direction]": "ASC",
            "settings[force_to_default_input_value]": "0",
            "settings[logged_in_user_visibility_relationship][OBJ0000063GBNLM9_inverse]": "0",
            "settings[limit_subset_field_path]": ":SUB0000445GBNLM1",
            "settings[allow_existing_invalid_value]": "0",
            "settings[show_value_history]": "0",
            "settings[presenter_settings][records_limit]": "75",
            "settings[presenter_settings][load_more_records_label]": "Click here to load more addresses",
            "settings[presenter_settings][min_characters]": "3",
            "settings[presenter_settings][exact_match_first]": "0",
            "settings[display_on_small_devices]": "true",
            "settings[display_on_medium_devices]": "true",
            "settings[display_on_large_devices]": "true",
            "settings[tiles_orientation]": "horizontal",
            "settings[message_offline_mode_callback]": "",
            "context_page_id": "PAG0000732GBNLM1",
            "form_check_ajax": csrf,
        }
        autocomplete_response = _request(
            session,
            "post",
            url_stem + autocomplete_url,
            "Council address lookup",
            headers=ajax_headers,
            data=autocomplete_data,
            params=params,
        )
        address_id = _require_match(
            r"([0-9]+)",
            _response_text(autocomplete_response, "Council address lookup"),
            "an address identifier",
        )

        form_data[list(form_data)[-2]] = address_id
        form = soup.find("form")
        submission_url = form.get("data-submit_destination") if form else None
        if not isinstance(submission_url, str) or not submission_url.strip():
            raise ScraperError("Council form did not contain a submission destination.")

        submission_response = _request(
            session,
            "post",
            url_stem + submission_url,
            "Council address submission",
            data=form_data,
            headers=headers,
        )
        redirect_url = _response_data(
            submission_response,
            "redirect_url",
            "Council address submission",
        )

        _request(
            session,
            "post",
            url_stem + redirect_url,
            "Council details page",
            headers=headers,
        )
        details_payload = {
            "_dummy": "1",
            "_session_storage": '{"_global":{"destination_stack":["w/webpage/find-bin-collection-day-show-details"]}}',
            "_update_page_content_request": "1",
        }
        details_response = _request(
            session,
            "post",
            url_stem + redirect_url,
            "Council details bootstrap",
            data=details_payload,
            headers=headers,
        )
        return _response_data(details_response, "data", "Council details bootstrap")
    finally:
        session.close()


if __name__ == "__main__":
    with open("address.txt", encoding="utf-8") as address_file:
        scrape_bin_date_website(address_file.readline())
