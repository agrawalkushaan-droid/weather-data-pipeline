"""Run the pipeline with python -m src from the project root."""

import argparse
from datetime import date
from pathlib import Path

from .pipeline import ROOT, clean, collect, history_window
from .report import exchange_samples, write_charts, write_excel
from .weather import WeatherAPIError


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat,
                        help="Exclusive end date in IST as YYYY-MM-DD")
    parser.add_argument("--reuse-raw", action="store_true",
                        help="Rebuild reports from the saved raw JSON")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    if args.reuse_raw and args.as_of:
        parser.error("--as-of only applies to a fresh collection")
    raw = ROOT / "data" / "openweather_raw.json"
    if not args.reuse_raw:
        try:
            collect(*history_window(args.as_of), raw)
        except WeatherAPIError as error:
            parser.exit(1, f"{error}\n")
    elif not raw.is_file():
        parser.error("Raw JSON is missing. Run once without --reuse-raw.")
    weather, air = clean(raw)
    exchange_samples(weather, ROOT / "data")
    write_excel(weather, air, args.output_dir / "weather_report.xlsx")
    write_charts(weather, air, args.output_dir)
    print(f"Exported {len(weather)} weather rows and {len(air)} air quality rows.")


if __name__ == "__main__":
    main()
