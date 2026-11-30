"""Ingestion command.

    python -m ingest --date 2026-11-01

Inside Docker:

    docker compose run --rm app python -m ingest --date 2026-11-01
"""

import argparse
import datetime as dt

from ingest.service import IngestionService


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="ingest", description="Ingest one day of meter reads.")
    parser.add_argument("--date", required=True, type=dt.date.fromisoformat, help="Local date, YYYY-MM-DD")
    parser.add_argument("--refetch", action="store_true")
    parser.add_argument("--report", action="store_true")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)

    # print(f"TODO: ingest reads for {args.date}")

    ingestion_service = IngestionService(
        date=args.date,
        refetch=args.refetch,
        report=args.report
    )

    ingestion_service.run()
    

if __name__ == "__main__":
    main()
