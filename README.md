# Stock Analysis Pipeline

**Author:** Donald Nyingifa
**Course:** BDACAP / Data Analytics with Capstone Project, Project 1 (Week 1): Environment, APIs, Git and Data Sourcing
**Repository:** https://github.com/YOUR-USERNAME/stock-analysis-pipeline  *(replace with the real link after pushing)*

> **AI Assistance Declaration:** I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist with reviewing and improving the folder structure, writing this README, checking library version compatibility, explaining the Alpha Vantage JSON response, evaluating data sources and suggesting data integrity checks.
>
> **Prompts used:** "Critique this folder structure for a stock data project (data/, scripts/, notebooks/, outputs/, docs/) and suggest improvements for keeping paths and API keys out of my scripts." and "Review my README for clarity. Is it obvious to a new team member what the project does, how to set it up and where each file lives?" (all other prompts are in `docs/AI_Prompt_Log.txt`).
>
> I manually verified all AI-generated outputs by running every script and notebook from a fresh virtual environment, running the unit tests, and checking each output file by hand.
>
> All final work, including calculations and scripting, was done by me. I take full responsibility for the accuracy, originality, and completeness of this submission.

## Purpose

This repository is the foundation for a stock market analysis project. It sets up a reproducible Python environment, connects to free financial data APIs, downloads daily price data (open, high, low, close, adjusted close and volume) for five large technology stocks, and checks that data for quality problems before any analysis begins. Later projects (cleaning, statistics, modelling) build on the files produced here.

**Tickers:** AAPL, MSFT, GOOGL, AMZN, TSLA
**Period:** 2 January 2024 to 31 December 2025, daily

## Project layout

```
stock-analysis-pipeline/
├── data/
│   ├── raw/                  untouched downloads, never edited by hand
│   │   ├── aapl_sample.csv   Part 2 API test output (100 most recent days)
│   │   └── <TICKER>_raw.csv  Part 5 datasets, one per ticker
│   └── processed/            cleaned data (filled in Project 2)
├── scripts/
│   ├── config.py             paths, tickers, dates and API key loading in one place
│   ├── check_environment.py  Part 1: verifies Python and library versions
│   ├── fetch_alpha_vantage.py Part 2: Alpha Vantage request with fallbacks, writes the API log
│   ├── fetch_yfinance.py     Part 2: yfinance download function (fallback source)
│   ├── generate_simulated_data.py  offline source used when the APIs cannot be reached
│   ├── gather_tickers.py     Part 5: downloads all five tickers, writes a source manifest
│   └── data_quality_check.py Part 5: integrity checks on the raw files
├── notebooks/
│   ├── 00_environment_test.ipynb           Part 1 test notebook
│   └── 01_data_gathering_and_quality.ipynb Part 5 inspection
├── tests/
│   └── test_alpha_vantage_parser.py  offline tests for the JSON parser
├── outputs/
│   ├── logs/                 api_test.log, gather.log, environment_check.txt
│   ├── figures/              charts saved by scripts and notebooks
│   ├── data_quality_report.csv
│   └── source_manifest.csv   which source each raw file came from
├── docs/                     reports, sourcing strategy, AI prompt log, screenshots
├── requirements.txt
├── .env.example              template for the API key (the real .env is never committed)
└── .gitignore
```

## Setup

```bash
git clone https://github.com/YOUR-USERNAME/stock-analysis-pipeline.git
cd stock-analysis-pipeline
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then paste your free Alpha Vantage key into .env
```

Get a free Alpha Vantage key at https://www.alphavantage.co/support/#api-key. The free tier allows 25 requests per day, so the scripts make as few calls as possible.

## How to run

Run everything from the project root:

```bash
python scripts/check_environment.py      # Part 1: environment check
python scripts/fetch_alpha_vantage.py    # Part 2: AAPL API test -> data/raw/aapl_sample.csv
python -m pytest -v tests/               # parser tests (no network needed)
python scripts/gather_tickers.py         # Part 5: five tickers -> data/raw/<TICKER>_raw.csv
python scripts/data_quality_check.py     # Part 5: integrity report
jupyter lab                              # open the notebooks
```

## Data sources and fallback order

| Order | Source | Needs a key | Used for |
|---|---|---|---|
| 1 | Alpha Vantage `TIME_SERIES_DAILY` | Yes (free) | Part 2 API test |
| 2 | yfinance (Yahoo Finance) | No | Part 2 fallback, first choice in Part 5 |
| 3 | Offline simulated Week 1 data | No | Used only when both APIs are unreachable |

Every run is logged in `outputs/logs/`, and `outputs/source_manifest.csv` records which source produced each file, so it is always clear whether a dataset is live or simulated.

**Current status of the data in this repository:** the build environment's network proxy blocked both APIs (HTTP 403 on the connection), which is recorded in `outputs/logs/api_test.log`. The CSVs in `data/raw/` therefore come from the offline simulated source, which uses a fixed random seed so they can be recreated exactly. Running `gather_tickers.py` on a machine with normal internet access replaces them with live data without any code changes.

## Folder structure: AI review and changes

My first layout was the five folders from the brief (`data/`, `scripts/`, `notebooks/`, `outputs/`, `docs/`). I asked AI to critique it. The suggestions and my decisions:

| AI suggestion | Decision |
|---|---|
| Split `data/` into `raw/` and `processed/` so raw downloads are never overwritten | Adopted |
| Put paths, tickers and dates in one `config.py` instead of repeating them in every script | Adopted |
| Keep the API key in a `.env` file excluded by `.gitignore`, and commit a `.env.example` template | Adopted |
| Add `requirements.txt` so the environment can be rebuilt with one command | Adopted |
| Add a `tests/` folder and test the parser offline | Adopted |
| Separate `outputs/logs/` and `outputs/figures/` | Adopted |
| Number notebooks so they sort in running order | Adopted |
| Move scripts into an installable `src/` package with `setup.py` | Not adopted for now; too heavy for five scripts |
| Keep data out of Git and use a tool such as DVC | Not adopted; the files are small and the assignment requires them in the repository |

## Next steps

* Project 2: clean the raw files (duplicates, gaps, invalid values, holiday rows) into `data/processed/`.
* Cross check prices against a second live provider once network access is available.
