"""Delete all stored data for one Discord user."""

from __future__ import annotations

import argparse
import logging

from .config import get_settings
from .db import init_db
from .services import AnalyticsService


def main() -> None:
    parser = argparse.ArgumentParser(description="Delete all stored data for one Discord user.")
    parser.add_argument("user_id", help="Discord user id.")
    parser.add_argument("--yes", action="store_true", help="Skip the confirmation prompt.")
    args = parser.parse_args()
    if not args.yes:
        answer = input(f"Type {args.user_id} to delete all data for this user: ")
        if answer.strip() != args.user_id:
            raise SystemExit("Confirmation failed. No data was deleted.")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = get_settings()
    init_db(settings.database_path)
    counts = AnalyticsService(settings.database_path).delete_user(args.user_id)
    logging.info(
        "Deleted %(messages)d messages, %(mentions)d mentions, and %(evals)d score rows.",
        counts,
    )
