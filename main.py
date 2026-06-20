"""
main.py
=======
Entry point for the Web Scraper & Data Extractor CLI tool.

Parses command-line arguments (target URL), runs the WebScraper
pipeline, and reports progress/results/errors with colorized terminal
output. All network and parsing failures are caught and reported with
clear, actionable messages -- the program never crashes with a raw
traceback.

Usage:
    python main.py --url https://quotes.toscrape.com
    python main.py                                      # uses the default URL

Author: Senior Python Development / Data Engineering Team
Project: CodeAlpha_Web_Scraper_Automation
"""

import argparse
import sys

import requests
from colorama import Fore, Style, init

import config
from scraper import WebScraper

# autoreset=True ensures each print() call's color resets automatically
# afterward, avoiding the need to manually append Style.RESET_ALL to
# every single string and preventing color from bleeding into
# subsequent, unrelated output.
init(autoreset=True)


def parse_args() -> argparse.Namespace:
    """Parse and validate command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description=(
            "Scrape a webpage for headings (h1/h2) and email addresses, "
            "and export the results to a timestamped CSV file."
        ),
    )
    parser.add_argument(
        "--url", "-u", type=str, default=config.DEFAULT_URL,
        help=(
            "Target webpage URL to scrape, including scheme "
            f"(e.g., https://example.com). Defaults to {config.DEFAULT_URL} "
            "if not provided."
        ),
    )
    return parser.parse_args()


def print_banner() -> None:
    """Print a styled startup banner."""
    print(Fore.CYAN + Style.BRIGHT + "=" * 60)
    print(Fore.CYAN + Style.BRIGHT + "  CodeAlpha Web Scraper & Data Extractor")
    print(Fore.CYAN + Style.BRIGHT + "=" * 60)


def run_scraper(url: str) -> int:
    """
    Execute the full scrape-and-export pipeline for a single URL,
    printing colorized progress, results, and any errors along the way.

    Args:
        url: The target webpage URL to scrape.

    Returns:
        Process exit code: 0 on success, 1 on any handled failure.
    """
    scraper = WebScraper(url)

    print(Fore.CYAN + f"[INFO] Target URL: {url}")
    print(Fore.CYAN + "[INFO] Fetching page content ...")

    try:
        scraper.fetch_html()
    except ValueError as exc:
        print(Fore.RED + f"[ERROR] Invalid URL: {exc}")
        return 1
    except requests.exceptions.Timeout:
        print(
            Fore.RED + f"[ERROR] The request to '{url}' timed out after "
            f"{config.REQUEST_TIMEOUT_SECONDS} seconds (after "
            f"{config.MAX_RETRY_ATTEMPTS} attempts). The server may be slow "
            "or unreachable."
        )
        return 1
    except requests.exceptions.ConnectionError:
        print(
            Fore.RED + f"[ERROR] Could not connect to '{url}' (after "
            f"{config.MAX_RETRY_ATTEMPTS} attempts). Please check the URL "
            "and your internet connection."
        )
        return 1
    except requests.exceptions.HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else "unknown"
        print(
            Fore.RED + f"[ERROR] The server responded with HTTP {status_code} "
            f"for '{url}'. The page may not exist or access may be restricted."
        )
        return 1
    except requests.exceptions.RequestException as exc:
        print(Fore.RED + f"[ERROR] Failed to fetch '{url}': {exc}")
        return 1

    print(Fore.GREEN + "[SUCCESS] Page fetched successfully.")
    print(Fore.CYAN + "[INFO] Parsing headings (h1/h2) ...")
    headings = scraper.parse_headings()
    print(Fore.GREEN + f"[SUCCESS] Found {len(headings)} heading(s).")

    print(Fore.CYAN + "[INFO] Scanning for email addresses ...")
    emails = scraper.extract_emails()
    print(Fore.GREEN + f"[SUCCESS] Found {len(emails)} unique email address(es).")

    if headings:
        print(Fore.YELLOW + "\nHeadings preview:")
        for heading in headings[:5]:
            print(Fore.WHITE + f"  - {heading}")
        if len(headings) > 5:
            print(Fore.WHITE + f"  ... and {len(headings) - 5} more.")

    if emails:
        print(Fore.YELLOW + "\nEmails found:")
        for email in emails:
            print(Fore.WHITE + f"  - {email}")

    if not scraper.has_results():
        print(
            Fore.YELLOW + "\n[INFO] No headings or emails were found on this "
            "page -- nothing to export."
        )
        return 0

    try:
        filepath = scraper.save_to_csv()
    except (ValueError, OSError) as exc:
        print(Fore.RED + f"\n[ERROR] Failed to save results: {exc}")
        return 1

    print(Fore.GREEN + Style.BRIGHT + f"\n[SUCCESS] Results saved to: {filepath}")
    return 0


def main() -> None:
    """CLI entry point."""
    args = parse_args()
    print_banner()

    try:
        exit_code = run_scraper(args.url)
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n[INFO] Interrupted by user.")
        sys.exit(130)
    except Exception as exc:  # noqa: BLE001 -- top-level safety net by design.
        # Catch-all so any unexpected bug never crashes the program with
        # a raw traceback in front of the end user.
        print(Fore.RED + f"\n[ERROR] An unexpected error occurred: {exc}")
        sys.exit(1)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
