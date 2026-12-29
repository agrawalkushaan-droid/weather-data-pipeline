# Weather Data Pipeline

**Live demo:** [Open the Weather Dashboard](https://weather-data-pipeline-dashboard.vercel.app/)

Collect current weather and current and historical air quality for Nagpur, Mumbai, and Delhi. The workflow preserves the OpenWeather responses, cleans and combines records using Pandas, and exports an Excel report with openpyxl and two Matplotlib charts.

## Run on Windows

From the project root in PowerShell, use Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Run the copy command only if you do not already have a .env file. Set OPENWEATHERMAP_API_KEY in .env. Git ignores that file. Run the pipeline from the project root:

```powershell
.\.venv\Scripts\python.exe -m src
```

The default history range is the seven complete calendar days preceding today in India Standard Time (IST). For November 27 through December 3, 2026, use the exclusive end date:

```powershell
.\.venv\Scripts\python.exe -m src --as-of 2026-12-04
```

The date argument changes only air quality history. Weather and current air quality are fetched at run time. To regenerate reports from saved JSON without API calls, run with --reuse-raw.

## Files produced

| File | Contents |
| --- | --- |
| data/openweather_raw.json | Original response payloads and history boundaries |
| data/weather_sample.csv, .txt, .xml | The same city and temperature sample in three formats, read back and compared |
| outputs/weather_report.xlsx | Weather and Air Quality sheets with filters, frozen headers and readable IST timestamps |
| outputs/temperature_by_city.png | Current temperature across the three cities |
| outputs/aqi_over_time.png | Hourly air quality history for the three cities |

One weather row represents a city snapshot. One air quality row represents a city, timestamp and source. The workbook leaves missing measurements blank. The AQI chart uses OpenWeather’s 1–5 scale.

## Notebook

Launch Jupyter from the project root with `.\.venv\Scripts\python.exe -m notebook` and open [notebooks/weather_pipeline.ipynb](notebooks/weather_pipeline.ipynb). Choose **Run All**. The notebook reads the saved raw JSON when available. Set REUSE_RAW to False to fetch fresh data.

Sources: [Current Weather](https://openweathermap.org/current), [Geocoding](https://openweathermap.org/api/geocoding-api), [Air Pollution](https://openweathermap.org/api/air-pollution).

### Sample run

The December 4, 2026 run collected three current weather rows, three current air quality rows, and 504 hourly air quality rows. The requested history covered November 27 through December 3 in IST.

| City | Current temperature (°C) | Historical AQI rows |
| --- | ---: | ---: |
| Delhi | 12.96 | 168 |
| Mumbai | 26.99 | 168 |
| Nagpur | 20.01 | 168 |

Source for the sample: OpenWeather. These temperatures are snapshots from the sample run.

## Interactive temperature dashboard

Run `python -m http.server 8000 --bind 127.0.0.1 --directory dashboard` from the project root and open [localhost:8000](http://localhost:8000). Select cities, a date, and an hour in IST to compare temperatures. The chart displays the entire selected day and highlights the selected hour. Expand the table for exact values.

This dashboard uses hourly temperature estimates from [Open-Meteo](https://open-meteo.com/en/docs) for the last seven completed days and uses a dated sample if live data is unavailable. It does not use or expose your OpenWeather key. The existing Excel and notebook workflow still uses OpenWeather.
