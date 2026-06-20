"""
config.py
=========
Centralized configuration for the Web Scraper & Data Extractor CLI tool.

Every other module (scraper.py, main.py) imports its constants from
here -- this is the SINGLE SOURCE OF TRUTH for default URLs, HTTP
request settings, and output file paths.

Author: Senior Python Development / Data Engineering Team
Project: CodeAlpha_Web_Scraper_Automation
"""

import os


# --------------------------------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Directory where scraped data CSV files are saved.
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Prefix and timestamp format used when naming exported CSV files.
# Final filename pattern: "{OUTPUT_FILENAME_PREFIX}_{timestamp}.csv"
OUTPUT_FILENAME_PREFIX = "scraped_data"
OUTPUT_TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"


# --------------------------------------------------------------------------
# 2. DEFAULT TARGET
# --------------------------------------------------------------------------
# Used when the user doesn't supply --url on the command line. This is a
# well-known, scraper-friendly demo site explicitly built for practicing
# web scraping, so it's a safe, stable default for first-time runs.
DEFAULT_URL = "https://quotes.toscrape.com"


# --------------------------------------------------------------------------
# 3. HTTP REQUEST CONFIGURATION
# --------------------------------------------------------------------------
# A realistic browser User-Agent reduces the chance of being blocked by
# sites that reject requests from the default `python-requests/X.Y.Z`
# User-Agent string.
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}

# Maximum time (in seconds) to wait for the server to respond before
# raising a requests.exceptions.Timeout.
REQUEST_TIMEOUT_SECONDS = 10

# Number of automatic retry attempts on transient network failures
# (e.g., a momentary DNS hiccup or connection reset) before giving up.
MAX_RETRY_ATTEMPTS = 3

# Seconds to wait between retry attempts.
RETRY_BACKOFF_SECONDS = 2


# --------------------------------------------------------------------------
# 4. PARSING CONFIGURATION
# --------------------------------------------------------------------------
# Which heading tags to extract text from, in document order.
HEADING_TAGS = ["h1", "h2"]

# Regex pattern for extracting email addresses from raw page text.
# This is a pragmatic, widely-used pattern that balances recall (catching
# the vast majority of real-world email formats) against precision
# (avoiding excessive false positives) -- it is not a full RFC 5322
# implementation, which would be far more complex than necessary here.
EMAIL_REGEX_PATTERN = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"


# --------------------------------------------------------------------------
# 5. CSV EXPORT SCHEMA
# --------------------------------------------------------------------------
# Column headers for the exported scraped-data CSV, in display order.
CSV_COLUMNS = ["Data Type", "Content"]
HEADING_DATA_TYPE_LABEL = "Heading"
EMAIL_DATA_TYPE_LABEL = "Email"
