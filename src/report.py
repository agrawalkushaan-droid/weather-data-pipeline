"""Write and verify sample formats, Excel, and charts."""

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from xml.etree import ElementTree as ET


def exchange_samples(weather: pd.DataFrame, directory: Path) -> None:
    """Round trip the same weather sample as CSV, tab-separated TXT, and XML."""
    directory.mkdir(parents=True, exist_ok=True)
    sample = weather[["City", "Temperature (°C)"]].rename(
        columns={"City": "city", "Temperature (°C)": "temperature_c"}
    )
    for extension, delimiter in (("csv", ","), ("txt", "\t")):
        path = directory / f"weather_sample.{extension}"
        sample.to_csv(path, sep=delimiter, index=False, encoding="utf-8")
        pd.testing.assert_frame_equal(pd.read_csv(path, sep=delimiter), sample,
                                      check_dtype=False)
    root = ET.Element("weather")
    for row in sample.itertuples(index=False):
        record = ET.SubElement(root, "observation")
        ET.SubElement(record, "city").text = row.city
        ET.SubElement(record, "temperature_c").text = (
            "" if pd.isna(row.temperature_c) else str(row.temperature_c)
        )
    path = directory / "weather_sample.xml"
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    restored = pd.DataFrame([{"city": node.findtext("city"),
                              "temperature_c": node.findtext("temperature_c")}
                             for node in ET.parse(path).getroot()])
    restored["temperature_c"] = pd.to_numeric(restored["temperature_c"], errors="coerce")
    pd.testing.assert_frame_equal(restored, sample, check_dtype=False)


def write_excel(weather: pd.DataFrame, air: pd.DataFrame, path: Path) -> None:
    workbook = Workbook()
    workbook.active.title = "Weather"
    for sheet, frame in ((workbook.active, weather),
                         (workbook.create_sheet("Air Quality"), air)):
        sheet.append(list(frame.columns))
        for row in frame.itertuples(index=False, name=None):
            sheet.append([
                None if pd.isna(value) else
                value.tz_localize(None).to_pydatetime() if isinstance(value, pd.Timestamp)
                else value for value in row
            ])
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="13535D")
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(vertical="center")
        sheet.row_dimensions[1].height = 26
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for index, column in enumerate(frame.columns, 1):
            sheet.column_dimensions[get_column_letter(index)].width = max(16, len(column) + 4)
            for row in sheet.iter_rows(min_row=2, min_col=index, max_col=index):
                cell = row[0]
                if column == "Observed IST":
                    cell.number_format = "yyyy-mm-dd hh:mm"
                elif isinstance(cell.value, float):
                    cell.number_format = "0.00"
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)


def write_charts(weather: pd.DataFrame, air: pd.DataFrame, directory: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    directory.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    data = weather.dropna(subset=["Temperature (°C)"])
    bars = ax.bar(data["City"], data["Temperature (°C)"], color="#217e86")
    ax.bar_label(bars, fmt="%.1f", padding=3)
    ax.margins(y=0.15)
    ax.set(title="Current temperature by city", ylabel="Temperature (°C)")
    fig.savefig(directory / "temperature_by_city.png", dpi=150)
    plt.close(fig)

    history = air.loc[air["Source"] == "air_history"]
    cities = weather["City"].tolist()
    fig, axes = plt.subplots(len(cities) or 1, 1, figsize=(10, 5.8),
                             sharex=True, sharey=True, squeeze=False,
                             layout="constrained")
    for ax, city in zip(axes[:, 0], cities):
        rows = history.loc[history["City"] == city]
        if not rows.empty:
            values = rows.set_index("Observed IST")["AQI (1–5)"].asfreq("h")
            ax.plot(values.index.tz_localize(None), values, color="#217e86",
                    marker=".", ms=3)
        else:
            ax.text(0.5, 0.5, "No hourly observations", transform=ax.transAxes,
                    ha="center", va="center")
        ax.set(title=city, yticks=range(1, 6), ylim=(0.75, 5.25))
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("Hourly air quality by city")
    fig.supylabel("OpenWeather AQI")
    axes[-1, 0].set_xlabel("Observation date (IST)")
    fig.savefig(directory / "aqi_over_time.png", dpi=150)
    plt.close(fig)
