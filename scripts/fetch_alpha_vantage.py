"""
Part 2: fetch AAPL daily prices from Alpha Vantage, with yfinance and an offline file as fallbacks.
Saves data/raw/aapl_sample.csv and writes every step to outputs/logs/api_test.log.

Run from the project root:  python scripts/fetch_alpha_vantage.py

Source order:
  1. Alpha Vantage TIME_SERIES_DAILY (needs ALPHAVANTAGE_API_KEY in .env)
  2. yfinance download (no key needed)
  3. Existing local file data/raw/AAPL_raw.csv (last 100 trading days), or simulated data if there is none

AI Assistance Declaration: I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist
with explaining the Alpha Vantage JSON structure, validating field meanings and designing the
error handling and fallback order.
Prompts used: "Explain the structure of an Alpha Vantage TIME_SERIES_DAILY JSON response, what each
field means, and which error messages I should check for before parsing the data."
I manually verified all AI-generated outputs by reading the Alpha Vantage documentation, running the
parser against a mock response in tests/test_alpha_vantage_parser.py and checking the API test log.
All final work, including calculations and scripting, was done by me. I take full responsibility for
the accuracy, originality, and completeness of this submission.
"""
import json
import logging
import sys

import pandas as pd
import requests

from config import LOG_DIR, RAW_DIR, get_alpha_vantage_key

SYMBOL = "AAPL"
URL = "https://www.alphavantage.co/query"
OUT_FILE = RAW_DIR / "aapl_sample.csv"
SAMPLE_COLUMNS = ["Date", "Open", "High", "Low", "Close", "Volume"]

# Log to both the console and outputs/logs/api_test.log
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.FileHandler(LOG_DIR / "api_test.log", mode="a"), logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("api_test")


class AlphaVantageError(RuntimeError):
    """Raised when Alpha Vantage answers but the payload is not usable."""


def parse_daily_json(payload):
    """Turn a TIME_SERIES_DAILY JSON payload into a tidy DataFrame.

    Expected structure:
      {"Meta Data": {"1. Information": ..., "2. Symbol": "AAPL", "3. Last Refreshed": "YYYY-MM-DD",
                     "4. Output Size": "Compact", "5. Time Zone": "US/Eastern"},
       "Time Series (Daily)": {"YYYY-MM-DD": {"1. open": "...", "2. high": "...", "3. low": "...",
                                              "4. close": "...", "5. volume": "..."}, ...}}
    Alpha Vantage returns HTTP 200 even for errors, so the error keys must be checked first.
    """
    for key in ("Error Message", "Note", "Information"):
        if key in payload:
            raise AlphaVantageError(f"{key}: {payload[key]}")
    if "Time Series (Daily)" not in payload:
        raise AlphaVantageError(f"Unexpected keys in response: {list(payload)}")

    df = pd.DataFrame.from_dict(payload["Time Series (Daily)"], orient="index")
    # "1. open" -> "Open" and so on; values arrive as strings, so convert them to numbers
    df.columns = [c.split(". ", 1)[1].title() for c in df.columns]
    df = df.apply(pd.to_numeric, errors="coerce")
    df.index.name = "Date"
    df = df.sort_index().reset_index()        # API returns newest first; store oldest first
    df["Volume"] = df["Volume"].astype("int64")
    return df[SAMPLE_COLUMNS]


def from_alpha_vantage():
    key = get_alpha_vantage_key()
    if not key:
        raise AlphaVantageError("ALPHAVANTAGE_API_KEY is not set (copy .env.example to .env and add your key)")
    params = {"function": "TIME_SERIES_DAILY", "symbol": SYMBOL, "outputsize": "compact", "apikey": key}
    log.info("Requesting %s TIME_SERIES_DAILY from Alpha Vantage", SYMBOL)
    resp = requests.get(URL, params=params, timeout=15)
    log.info("HTTP status %s, %d bytes", resp.status_code, len(resp.content))
    resp.raise_for_status()
    payload = resp.json()
    meta = payload.get("Meta Data", {})
    log.info("Meta Data: symbol=%s last_refreshed=%s time_zone=%s",
             meta.get("2. Symbol"), meta.get("3. Last Refreshed"), meta.get("5. Time Zone"))
    (RAW_DIR / "aapl_alpha_vantage_response.json").write_text(json.dumps(payload, indent=1))
    return parse_daily_json(payload)


def from_yfinance():
    from fetch_yfinance import download_ticker
    log.info("Trying yfinance fallback for %s", SYMBOL)
    df = download_ticker(SYMBOL)
    return df[SAMPLE_COLUMNS].tail(100).reset_index(drop=True)


def from_offline_file():
    path = RAW_DIR / f"{SYMBOL}_raw.csv"
    if path.exists():
        log.info("Using existing local file %s", path.relative_to(RAW_DIR.parents[1]))
    else:
        from config import SIM_DIR
        from generate_simulated_data import generate
        log.info("No local file, generating simulated data in data/simulated/")
        generate(only=[SYMBOL])
        path = SIM_DIR / f"{SYMBOL}_raw.csv"
    df = pd.read_csv(path)
    return df[SAMPLE_COLUMNS].tail(100).reset_index(drop=True)


def main():
    log.info("=" * 70)
    log.info("API test started")
    sources = [("Alpha Vantage", from_alpha_vantage), ("yfinance", from_yfinance),
               ("local file", from_offline_file)]
    for name, func in sources:
        try:
            df = func()
            log.info("SUCCESS via %s: %d rows, %s to %s", name, len(df), df["Date"].iloc[0], df["Date"].iloc[-1])
            df.to_csv(OUT_FILE, index=False)
            log.info("Saved %s", OUT_FILE.relative_to(RAW_DIR.parents[1]))
            log.info("Missing values per column: %s", df.isna().sum().to_dict())
            return 0
        except Exception as err:  # keep going to the next source, but record exactly why this one failed
            log.warning("%s failed: %s: %s", name, type(err).__name__, str(err)[:200])
    log.error("All sources failed, no file written")
    return 1


if __name__ == "__main__":
    sys.exit(main())
