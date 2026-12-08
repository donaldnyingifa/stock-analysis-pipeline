"""
Part 5: retrieve daily OHLCV data for five tickers and save one CSV per ticker in data/raw/.
Run from the project root:  python scripts/gather_tickers.py            (try live sources first)
                            python scripts/gather_tickers.py --offline  (skip the network)

For each ticker the script tries yfinance, then Alpha Vantage. If both fail it keeps the file already
in data/raw/ (so a failed run never replaces real data), and only if there is none does it fall back to
the offline simulated dataset. Whichever source is used is recorded in outputs/source_manifest.csv so the
origin of every file is always known.

AI Assistance Declaration: I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist
with structuring the multi source download loop and the source manifest.
Prompts used: "Help me structure a Python script that downloads OHLCV data for five tickers, falls
back to another source if one fails, respects the Alpha Vantage free tier limit, and records which
source each file came from."
I manually verified all AI-generated outputs by running the script, reading the log and manifest,
and opening each CSV to confirm the columns and row counts.
All final work, including calculations and scripting, was done by me. I take full responsibility for
the accuracy, originality, and completeness of this submission.
"""
import argparse
import logging
import sys
import time
from datetime import datetime

import pandas as pd

from config import LOG_DIR, OHLCV_COLUMNS, OUTPUTS_DIR, RAW_DIR, SIM_DIR, TICKERS, get_alpha_vantage_key

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.FileHandler(LOG_DIR / "gather.log", mode="a"), logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("gather")
logging.getLogger("yfinance").setLevel(logging.CRITICAL)   # our own WARNING line already records the failure


def try_yfinance(ticker):
    from fetch_yfinance import download_ticker
    return download_ticker(ticker)


def try_alpha_vantage(ticker):
    import requests
    from fetch_alpha_vantage import parse_daily_json
    key = get_alpha_vantage_key()
    if not key:
        raise RuntimeError("no Alpha Vantage key configured")
    resp = requests.get("https://www.alphavantage.co/query", timeout=15, params={
        "function": "TIME_SERIES_DAILY", "symbol": ticker, "outputsize": "full", "apikey": key})
    resp.raise_for_status()
    df = parse_daily_json(resp.json())
    df = df[(df["Date"] >= "2024-01-01") & (df["Date"] <= "2025-12-31")]
    df["Adj Close"] = df["Close"]          # the free endpoint has no adjusted close
    time.sleep(13)                         # stay under 5 requests per minute on the free tier
    return df[OHLCV_COLUMNS]


def try_existing(ticker):
    """Keep the file already in data/raw/ (for example an earlier live download) instead of replacing it."""
    path = RAW_DIR / f"{ticker}_raw.csv"
    if not path.exists():
        raise FileNotFoundError(f"no existing file {path.name}")
    return pd.read_csv(path)


def try_offline(ticker):
    """Last resort: simulated data, generated in data/simulated/ and used only when no real file exists."""
    from generate_simulated_data import generate
    generate(only=[ticker])
    return pd.read_csv(SIM_DIR / f"{ticker}_raw.csv")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="skip live sources")
    args = parser.parse_args()

    log.info("=" * 70)
    log.info("Gathering %s (offline=%s)", ", ".join(TICKERS), args.offline)
    manifest = []
    for ticker in TICKERS:
        sources = [] if args.offline else [("yfinance", try_yfinance), ("Alpha Vantage", try_alpha_vantage)]
        sources += [("existing local file (kept)", try_existing), ("offline simulated data", try_offline)]
        for name, func in sources:
            try:
                df = func(ticker)
                path = RAW_DIR / f"{ticker}_raw.csv"
                df.to_csv(path, index=False)
                log.info("%-5s saved from %-30s %4d rows  %s to %s", ticker, name, len(df),
                         df["Date"].min(), df["Date"].max())
                manifest.append({"Ticker": ticker, "Source": name, "Rows": len(df),
                                 "First date": df["Date"].min(), "Last date": df["Date"].max(),
                                 "File": f"data/raw/{ticker}_raw.csv",
                                 "Retrieved": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
                break
            except Exception as err:
                log.warning("%-5s %s failed: %s", ticker, name, str(err).splitlines()[0][:150])

    pd.DataFrame(manifest).to_csv(OUTPUTS_DIR / "source_manifest.csv", index=False)
    log.info("Manifest written to outputs/source_manifest.csv (%d of %d tickers saved)", len(manifest), len(TICKERS))
    return 0 if len(manifest) == len(TICKERS) else 1


if __name__ == "__main__":
    sys.exit(main())
