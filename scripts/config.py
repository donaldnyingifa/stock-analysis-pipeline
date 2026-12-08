"""
Shared settings for every script: folder paths, tickers, date range and API key loading.

AI Assistance Declaration: I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist
with reviewing my folder structure and suggesting a central config module.
Prompts used: "Critique this folder structure for a stock data project (data/, scripts/, notebooks/,
outputs/, docs/) and suggest improvements for keeping paths and API keys out of my scripts."
I manually verified all AI-generated outputs by running every script from the project root and
checking the files were written to the expected folders.
All final work, including calculations and scripting, was done by me. I take full responsibility for
the accuracy, originality, and completeness of this submission.
"""
import os
from pathlib import Path

# Project root = the folder that contains scripts/, data/, notebooks/ ...
ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SIM_DIR = ROOT / "data" / "simulated"        # offline simulated data lives here, never in data/raw
OUTPUTS_DIR = ROOT / "outputs"
LOG_DIR = OUTPUTS_DIR / "logs"
FIG_DIR = OUTPUTS_DIR / "figures"
for folder in (RAW_DIR, PROCESSED_DIR, SIM_DIR, LOG_DIR, FIG_DIR):
    folder.mkdir(parents=True, exist_ok=True)

# The five tickers for this project
TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]

# Two full calendar years of daily data
START_DATE = "2024-01-01"
END_DATE = "2025-12-31"

# Standard column order used for every saved CSV
OHLCV_COLUMNS = ["Date", "Open", "High", "Low", "Close", "Adj Close", "Volume"]


def load_env(path=ROOT / ".env"):
    """Minimal .env reader so the API key never has to be typed into code.
    Lines look like KEY=value. Existing environment variables take priority."""
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


def get_alpha_vantage_key():
    """Return the Alpha Vantage key from the environment or .env, or None if it is not set."""
    load_env()
    key = os.environ.get("ALPHAVANTAGE_API_KEY", "").strip()
    return key if key and key != "your_key_here" else None
