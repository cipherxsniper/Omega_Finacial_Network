#!/usr/bin/env python3
import os
import sys
import logging
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

def validate_env():
    """
    Mandatory startup guard. System must fail fast if DATABASE_URL or TELEGRAM_BOT_TOKEN is missing.
    """
    required_vars = ["DATABASE_URL", "TELEGRAM_BOT_TOKEN"]
    missing = [var for var in required_vars if not os.getenv(var)]
    
    if missing:
        print("CRITICAL ERROR: Environment variables missing.")
        for var in missing:
            print(f"  - {var} is REQUIRED")
        print("\nNo silent fallback or mock mode allowed. System exiting.")
        sys.exit(1)

    # Optional but recommended
    if not os.getenv("LOG_LEVEL"):
        os.environ["LOG_LEVEL"] = "INFO"

def get_db_url():
    return os.getenv("DATABASE_URL")

def get_bot_token():
    return os.getenv("TELEGRAM_BOT_TOKEN")

if __name__ == "__main__":
    validate_env()
    print("Environment validation PASSED.")
