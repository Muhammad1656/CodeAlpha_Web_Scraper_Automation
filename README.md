# CodeAlpha_Web_Scraper_Automation

> A production-grade CLI tool that automates extracting headings and email addresses from any webpage, with colorized terminal feedback and automatic, timestamped CSV export.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![requests](https://img.shields.io/badge/requests-2.31%2B-orange)
![BeautifulSoup4](https://img.shields.io/badge/BeautifulSoup4-4.12%2B-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## 📌 Overview

This project is a command-line **Web Scraper & Data Extractor**, built as a task-automation tool: point it at any URL, and it fetches the page, pulls out every `<h1>`/`<h2>` heading and every email address visible on the page, and saves the combined results to a clean, timestamped CSV file — all in one command.

It's designed around a clear separation between *scraping logic* (`scraper.py`'s `WebScraper` class — fully reusable, with no knowledge of the CLI or terminal colors) and *presentation* (`main.py` — argument parsing, colorized progress/error messages, exit codes). This means `WebScraper` could be dropped into a different application (a web backend, a scheduled batch job, a test suite) without any changes.

### Key Features

- 🌐 **Fetches any webpage** via a realistic browser User-Agent, with automatic retries on transient network failures.
- 🏷️ **Extracts headings** (`<h1>`, `<h2>`) in true document order.
- 📧 **Extracts email addresses** via regex, scanning only visible page text (deliberately excluding `<script>`/`<style>` content to avoid false positives from minified JS or analytics snippets), with automatic case-insensitive de-duplication.
- 🎨 **Colorized terminal output** — cyan for progress, green for success, red for errors — via `colorama`.
- 📄 **Automatic timestamped CSV export** to the `output/` directory.
- 🛑 **Comprehensive error handling** — connection errors, timeouts, HTTP error codes (404/500/etc.), and malformed URLs are all caught and reported with a clear, specific message. The tool never crashes with a raw traceback.
- 🔁 **Smart retry logic** — transient errors (connection issues, timeouts) are retried automatically with a short backoff; permanent errors (like a 404) fail fast instead of wasting retry attempts on a request that will never succeed.

---

## 🏗️ Architecture

### Project Structure

```
CodeAlpha_Web_Scraper_Automation/
├── config.py              # Default URL, request headers, regex pattern, paths
├── scraper.py               # WebScraper class -- fetch, parse, extract, export
├── main.py                   # CLI entry point: argparse + colorama presentation
├── requirements.txt           # Python dependencies
├── README.md                  # This file
└── output/                      # Timestamped scraped-data CSVs -- created at runtime
```

### Pipeline Flow

```
argparse (--url)
        │
        ▼
WebScraper.fetch_html()  ──► requests.get() with retries on transient errors
        │
        ▼
WebScraper.parse_headings()  ──► BeautifulSoup find_all(["h1", "h2"]) in document order
        │
        ▼
WebScraper.extract_emails()  ──► strip <script>/<style>, regex-scan visible text, dedupe
        │
        ▼
WebScraper.save_to_csv()  ──► output/scraped_data_{timestamp}.csv
```

### Design Notes

- **Why scan visible text instead of raw HTML for emails?** Scanning raw HTML would pick up email-like strings buried inside JavaScript (e.g., regex literals or analytics tracking code) that aren't genuine page content. `scraper.py` explicitly removes `<script>` and `<style>` tags before running the email regex, so only text a real visitor would actually see is considered.
- **Why retry some errors but not others?** `ConnectionError` and `Timeout` are often transient — a flaky network link or a momentarily busy server might succeed on a second attempt. An `HTTPError` (404, 500, etc.) is not transient: retrying the exact same request will produce the exact same error, so the tool fails fast instead of wasting time.

---

## 🚀 Installation

### Prerequisites
- Python 3.10 or higher

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/Muhammad1656/CodeAlpha_Web_Scraper_Automation.git
cd CodeAlpha_Web_Scraper_Automation

# 2. (Recommended) Create a virtual environment
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 🎯 Usage

### Basic usage

```bash
python main.py --url https://quotes.toscrape.com
```

### Using the short flag

```bash
python main.py -u https://quotes.toscrape.com
```

### Running with no arguments (uses the built-in default URL)

```bash
python main.py
```

### Example Output

```
============================================================
  CodeAlpha Web Scraper & Data Extractor
============================================================
[INFO] Target URL: https://quotes.toscrape.com
[INFO] Fetching page content ...
[SUCCESS] Page fetched successfully.
[INFO] Parsing headings (h1/h2) ...
[SUCCESS] Found 1 heading(s).
[INFO] Scanning for email addresses ...
[SUCCESS] Found 0 unique email address(es).

Headings preview:
  - Quotes to Scrape

[SUCCESS] Results saved to: output/scraped_data_20260620_090512.csv
```

### CLI Options

| Flag | Short | Description | Default |
|---|---|---|---|
| `--url` | `-u` | Target webpage URL to scrape (must include scheme, e.g. `https://`) | `https://quotes.toscrape.com` |
| `--help` | `-h` | Show usage help and exit | — |

### Exported CSV Format

```csv
Data Type,Content
Heading,Welcome to the Test Page
Heading,Section One: Getting Started
Email,support@example.com
Email,sales@example.com
```

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| **requests** | Fetching webpage HTML over HTTP/HTTPS |
| **BeautifulSoup4** | Parsing HTML and extracting heading tags |
| **re (stdlib)** | Regex-based email address extraction |
| **argparse (stdlib)** | Command-line argument parsing |
| **colorama** | Cross-platform colorized terminal output |
| **csv (stdlib)** | Writing the exported scraped-data CSV |

---

## 🧩 Troubleshooting

- **`HTTP 403` or `HTTP 401` errors** — Some sites block automated requests entirely, regardless of User-Agent. This tool is intended for sites that permit scraping (always check a site's `robots.txt` and terms of service before scraping it).
- **`Could not connect` after 3 attempts** — Check your internet connection and double-check the URL is reachable in a regular browser.
- **`No headings or emails were extracted`** — The target page may not use `<h1>`/`<h2>` tags for its headings, or may genuinely contain no visible email addresses. This is expected behavior, not a bug.
- **Colors don't render on Windows Command Prompt** — Use Windows Terminal or PowerShell on Windows 10+; `colorama.init()` handles ANSI translation automatically on modern terminals.

---

## ⚖️ Ethical Use Notice

Always respect a website's `robots.txt` rules and terms of service before scraping it. This tool is intended for educational use and for scraping sites that explicitly permit automated access (such as the default `quotes.toscrape.com`, which is purpose-built for scraping practice).

---

## 📄 License

This project is released under the MIT License.
