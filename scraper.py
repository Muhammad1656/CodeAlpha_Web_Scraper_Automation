"""
scraper.py
==========
Core scraping logic for the Web Scraper & Data Extractor CLI tool.

Defines the WebScraper class, which encapsulates fetching a webpage's
HTML, parsing out heading text (h1/h2), extracting email addresses via
regex, and exporting the combined results to a timestamped CSV file.

Author: Senior Python Development / Data Engineering Team
Project: CodeAlpha_Web_Scraper_Automation
"""

import csv
import os
import re
import time
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

import config


class WebScraper:
    """
    Fetches a target webpage, extracts headings (h1/h2) and email
    addresses, and exports the combined results to CSV.

    Each public method is independently usable -- e.g., fetch_html() and
    extract_emails() can be tested or reused without going through the
    full scrape-and-export pipeline.
    """

    def __init__(self, url: str) -> None:
        """
        Initialize the scraper for a specific target URL.

        Args:
            url: The target webpage URL to scrape. Validated lazily on
                the first fetch_html() call, not at construction time.
        """
        self.url = url
        self.html: Optional[str] = None
        self.headings: list[str] = []
        self.emails: list[str] = []

    @staticmethod
    def is_valid_url(url: str) -> bool:
        """
        Perform a basic structural sanity check on a URL (scheme + host
        present) before attempting a network request.

        Args:
            url: The URL string to validate.

        Returns:
            True if the URL has both a scheme (http/https) and a network
            location (domain), False otherwise.
        """
        try:
            parsed = urlparse(url)
            return bool(parsed.scheme in ("http", "https") and parsed.netloc)
        except ValueError:
            return False

    def fetch_html(self) -> str:
        """
        Fetch the raw HTML content of self.url, with automatic retries
        on transient network errors.

        Returns:
            The page's HTML content as a string.

        Raises:
            ValueError: If self.url is structurally invalid (missing
                scheme or domain).
            requests.exceptions.ConnectionError: If the host cannot be
                reached after all retry attempts are exhausted.
            requests.exceptions.Timeout: If the server doesn't respond
                within config.REQUEST_TIMEOUT_SECONDS after all retries.
            requests.exceptions.HTTPError: If the server returns a 4xx/5xx
                status code.
            requests.exceptions.RequestException: For any other
                request-related failure not covered above.
        """
        if not self.is_valid_url(self.url):
            raise ValueError(
                f"'{self.url}' is not a valid URL. Please include a scheme "
                "(e.g., 'https://') and a domain, e.g., 'https://example.com'."
            )

        last_exception: Optional[Exception] = None

        for attempt in range(1, config.MAX_RETRY_ATTEMPTS + 1):
            try:
                response = requests.get(
                    self.url,
                    headers=config.REQUEST_HEADERS,
                    timeout=config.REQUEST_TIMEOUT_SECONDS,
                )
                response.raise_for_status()  # Raises HTTPError for 4xx/5xx.
                self.html = response.text
                return self.html

            except requests.exceptions.HTTPError:
                # HTTP errors (404, 500, etc.) are not transient -- retrying
                # the exact same request will not produce a different
                # result, so we fail fast instead of wasting retry attempts.
                raise

            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
                # These ARE potentially transient (e.g., a flaky network
                # link or a momentarily overloaded server), so we retry
                # with a short backoff before giving up entirely.
                last_exception = exc
                if attempt < config.MAX_RETRY_ATTEMPTS:
                    time.sleep(config.RETRY_BACKOFF_SECONDS)
                    continue
                raise

            except requests.exceptions.RequestException as exc:
                # Catches anything else from the requests library (e.g.,
                # InvalidURL, TooManyRedirects) that isn't worth retrying.
                raise

        # Defensive fallback -- should be unreachable given the raise
        # statements above, but keeps static analyzers happy and guards
        # against any future refactor accidentally falling through.
        if last_exception is not None:
            raise last_exception
        raise RuntimeError("fetch_html() failed without a specific exception.")

    def parse_headings(self) -> list[str]:
        """
        Extract all heading text (tags configured in config.HEADING_TAGS,
        by default h1 and h2) from the fetched HTML, in document order.

        Returns:
            A list of stripped heading strings. Empty headings (e.g.,
            an <h2> containing only whitespace or a nested icon with no
            text) are skipped.

        Raises:
            RuntimeError: If called before fetch_html() has successfully
                populated self.html.
        """
        if self.html is None:
            raise RuntimeError(
                "No HTML has been fetched yet. Call fetch_html() before "
                "parse_headings()."
            )

        soup = BeautifulSoup(self.html, "html.parser")

        # A single find_all() call with a LIST of tag names returns matches
        # in true document order (the order they appear in the page).
        # Looping over each tag name separately (e.g., find_all("h1") then
        # find_all("h2")) would instead group all h1s before all h2s,
        # losing the page's actual reading order -- which matters for
        # producing a sensible, human-readable export.
        headings = []
        for tag in soup.find_all(config.HEADING_TAGS):
            text = tag.get_text(strip=True)
            if text:
                headings.append(text)

        self.headings = headings
        return self.headings

    def extract_emails(self) -> list[str]:
        """
        Scan the fetched HTML's visible text for email addresses using
        the regex pattern configured in config.EMAIL_REGEX_PATTERN,
        returning a de-duplicated, order-preserved list.

        Note: we deliberately scan get_text() (visible text) rather than
        the raw HTML string, so we don't accidentally match email-like
        substrings buried inside <script>/<style> blocks, HTML comments,
        or obfuscated tracking-pixel URLs that aren't genuine page content.

        Returns:
            A list of unique email addresses found, in first-seen order.

        Raises:
            RuntimeError: If called before fetch_html() has successfully
                populated self.html.
        """
        if self.html is None:
            raise RuntimeError(
                "No HTML has been fetched yet. Call fetch_html() before "
                "extract_emails()."
            )

        soup = BeautifulSoup(self.html, "html.parser")

        # Strip out <script> and <style> contents entirely -- their text
        # is never genuine page content and is a common source of false
        # positive "emails" (e.g., minified JS containing '@' in regex
        # literals or analytics snippets).
        for unwanted_tag in soup(["script", "style"]):
            unwanted_tag.decompose()

        visible_text = soup.get_text(separator=" ")
        raw_matches = re.findall(config.EMAIL_REGEX_PATTERN, visible_text)

        # De-duplicate while preserving first-seen order and normalizing
        # case (emails are technically case-insensitive in the domain
        # part, and in practice almost always so in the local part too).
        seen = set()
        unique_emails = []
        for email in raw_matches:
            normalized = email.lower()
            if normalized not in seen:
                seen.add(normalized)
                unique_emails.append(email)

        self.emails = unique_emails
        return self.emails

    def has_results(self) -> bool:
        """Return True if at least one heading or email was extracted."""
        return bool(self.headings or self.emails)

    def save_to_csv(self, output_dir: Optional[str] = None) -> str:
        """
        Export the extracted headings and emails to a timestamped CSV
        file with columns defined in config.CSV_COLUMNS.

        Args:
            output_dir: Directory in which to save the CSV file. Defaults
                to config.OUTPUT_DIR if not provided.

        Returns:
            The full path of the saved CSV file.

        Raises:
            ValueError: If no headings or emails were extracted (nothing
                to save).
            OSError: If the file cannot be written (e.g., permissions
                issue or invalid output directory).
        """
        if not self.has_results():
            raise ValueError(
                "No headings or emails were extracted from this page -- "
                "there is nothing to save. The page may not use <h1>/<h2> "
                "tags, or may not contain any visible email addresses."
            )

        target_dir = output_dir if output_dir is not None else config.OUTPUT_DIR
        os.makedirs(target_dir, exist_ok=True)

        timestamp = datetime.now().strftime(config.OUTPUT_TIMESTAMP_FORMAT)
        filename = f"{config.OUTPUT_FILENAME_PREFIX}_{timestamp}.csv"
        filepath = os.path.join(target_dir, filename)

        try:
            with open(filepath, mode="w", newline="", encoding="utf-8") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(config.CSV_COLUMNS)

                for heading in self.headings:
                    writer.writerow([config.HEADING_DATA_TYPE_LABEL, heading])

                for email in self.emails:
                    writer.writerow([config.EMAIL_DATA_TYPE_LABEL, email])

        except OSError as exc:
            raise OSError(
                f"Failed to write scraped data to '{filepath}'. "
                f"Original error: {exc}"
            ) from exc

        return filepath

    def run(self) -> str:
        """
        Convenience method that runs the full pipeline end-to-end: fetch,
        parse headings, extract emails, and save to CSV.

        Returns:
            The full path of the saved CSV file.

        Raises:
            Any exception raised by fetch_html(), parse_headings(),
            extract_emails(), or save_to_csv() propagates unchanged --
            this method does not swallow errors, leaving error-handling
            and user messaging to the caller (main.py).
        """
        self.fetch_html()
        self.parse_headings()
        self.extract_emails()
        return self.save_to_csv()
