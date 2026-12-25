"""Collect and clean weather and air quality data."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd

IST = timezone(timedelta(hours=5, minutes=30), "IST")
CITIES = ("Nagpur", "Mumbai", "Delhi")
ROOT = Path(__file__).resolve().parents[1]
POLLUTANTS = ("co", "no", "no2", "o3", "so2", "pm2_5", "pm10", "nh3")


def history_window(as_of: date | None = None) -> tuple[datetime, datetime]:
    """Return the start and exclusive end of the preceding seven IST dates."""
    today = as_of or datetime.now(IST).date()
    end = datetime.combine(today, time.min, IST)
    return end - timedelta(days=7), end


def collect(start: datetime, end: datetime, raw_path: Path) -> None:
    from .weather import (
        fetch_air_quality, fetch_air_quality_history, fetch_current_weather, geocode,
    )

    records = []
    for city in CITIES:
        location = geocode(city)
        lat, lon = location["lat"], location["lon"]
        records.append({
            "city": city,
            "location": location,
            "weather": fetch_current_weather(f"{city},IN"),
            "air_current": fetch_air_quality(lat, lon),
            "air_history": fetch_air_quality_history(
                lat, lon, int(start.timestamp()), int(end.timestamp()) - 1
            ),
        })
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot = {"history_start": start.isoformat(), "history_end": end.isoformat(),
                "collected_at": datetime.now(IST).isoformat(), "cities": records}
    raw_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")


def _local_time(series: pd.Series) -> pd.Series:
    import pandas as pd

    return pd.to_datetime(
        pd.to_numeric(series, errors="coerce"), unit="s", utc=True, errors="coerce"
    ).dt.tz_convert(IST)


def clean(raw_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    import pandas as pd

    snapshot = json.loads(raw_path.read_text(encoding="utf-8"))
    weather_rows, air_rows = [], []
    for record in snapshot["cities"]:
        city = record["city"]
        weather_rows.append({**record["weather"], "city": city})
        for kind in ("air_current", "air_history"):
            for reading in record[kind]["list"]:
                air_rows.append({**reading, "city": city, "source": kind})

    weather_fields = {
        "city": "City", "dt": "Observed IST", "main.temp": "Temperature (°C)",
        "main.feels_like": "Feels like (°C)", "main.humidity": "Humidity (%)",
        "main.pressure": "Pressure (hPa)", "wind.speed": "Wind (m/s)",
    }
    air_fields = {"city": "City", "source": "Source", "dt": "Observed IST",
                  "main.aqi": "AQI (1–5)"}
    air_fields.update({f"components.{name}": f"{name.upper()} (µg/m³)"
                       for name in POLLUTANTS})
    weather = pd.json_normalize(weather_rows).reindex(columns=weather_fields)
    air = pd.json_normalize(air_rows).reindex(columns=air_fields)
    for table, fields in ((weather, weather_fields), (air, air_fields)):
        table["dt"] = _local_time(table["dt"])
        for column in fields.keys() - {"city", "source", "dt"}:
            table[column] = pd.to_numeric(table[column], errors="coerce")
        table.dropna(subset=["city", "dt"], inplace=True)
        table.rename(columns=fields, inplace=True)
    air = air.loc[(air["Source"] == "air_current") |
                  air["Observed IST"].between(pd.Timestamp(snapshot["history_start"]),
                                               pd.Timestamp(snapshot["history_end"]),
                                               inclusive="left")]
    weather = weather.drop_duplicates("City").sort_values("City").reset_index(drop=True)
    air = (air.drop_duplicates(["City", "Source", "Observed IST"])
           .sort_values(["City", "Observed IST", "Source"]).reset_index(drop=True))
    return weather, air


