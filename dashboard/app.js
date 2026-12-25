"use strict";
const $ = id => document.getElementById(id);
const cities = [
  {name:"Nagpur", lat:21.1458, lon:79.0882, color:"#00786f"},
  {name:"Mumbai", lat:19.076, lon:72.8777, color:"#b14c19"},
  {name:"Delhi", lat:28.6139, lon:77.209, color:"#5945a4"},
  {name:"Bengaluru", lat:12.9716, lon:77.5946, color:"#1768ac"}
];
const hours = Array.from({length:24}, (_,h) => String(h).padStart(2,"0")+":00");
let datasets, dates;
const selected = () => cities.filter(city => $("cities").querySelector('[value="'+city.name+'"]').checked);
$("cities").innerHTML = cities.map(({name}) => '<label><input type="checkbox" value="'+name+'" checked> '+name+'</label>').join("");
$("hour").innerHTML = hours.map(hour => '<option>'+hour+'</option>').join("");
$("hour").value = "12:00";
for (const id of ["cities","day","hour"]) $(id).addEventListener("change",render);
$("refresh").addEventListener("click",load);

function compareData(payload) {
  if (!Array.isArray(payload) || payload.length !== cities.length) throw Error("Incomplete city data");
  const result = payload.map(item => {
    const times = item.hourly?.time, values = item.hourly?.temperature_2m;
    if (!Array.isArray(times) || !Array.isArray(values) || times.length !== values.length || !times.every(time => typeof time === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:00$/.test(time))) throw Error("Missing hourly data");
    return new Map(times.map((time,i) => [time, Number.isFinite(values[i]) ? values[i] : null]));
  });
  const days = [...new Set([...result[0].keys()].map(time => time.slice(0,10)))].sort()
    .filter(day => hours.every(hour => result.every(city => city.has(day+"T"+hour))));
  if (!days.length) throw Error("No comparable dates");
  return [result, days];
}

async function load() {
  $("refresh").disabled = true;
  $("status").textContent = "Loading hourly temperatures…";
  const query = new URLSearchParams({
    latitude:cities.map(c=>c.lat).join(","), longitude:cities.map(c=>c.lon).join(","),
    hourly:"temperature_2m", timezone:"Asia/Kolkata", past_days:"7", forecast_days:"0"
  });
  try {
    const response = await fetch("https://api.open-meteo.com/v1/forecast?"+query,
      {signal:AbortSignal.timeout(10000),cache:"no-store"});
    if (!response.ok) throw Error("Live data unavailable");
    [datasets,dates] = compareData(await response.json());
    $("status").textContent = "Live data loaded · "+dates[0]+" to "+dates.at(-1)+" (IST)";
  } catch {
    try {
      if (datasets) throw Error("Keep current data");
      const response = await fetch("sample.json");
      if (!response.ok) throw Error("Sample unavailable");
      [datasets,dates] = compareData(await response.json());
      $("status").textContent = "Live data unavailable. Showing saved Open-Meteo data · "+dates[0]+" to "+dates.at(-1)+".";
    } catch {
      $("status").textContent = datasets
        ? "Refresh failed. Still showing the previously loaded dates."
        : "Temperature data could not be loaded. Check your connection and try Refresh data.";
    }
  } finally {
    if (datasets) {
      const previous = $("day").value;
      $("day").innerHTML = dates.map(day => '<option>'+day+'</option>').join("");
      $("day").value = dates.includes(previous) ? previous : dates.at(-1);
      render();
    }
    $("refresh").disabled = false;
  }
}

function render() {
  if (!datasets) return;
  const active = selected(), day = $("day").value, hour = $("hour").value;
  const series = active.map(city => ({
    ...city, values:hours.map(h=>datasets[cities.indexOf(city)].get(day+"T"+h))
  }));
  const hourIndex = hours.indexOf(hour);
  const format = value => Number.isFinite(value) ? value.toFixed(1)+" °C" : "Unavailable";
  $("cards").innerHTML = series.map(city => '<article style="--line:'+city.color+'">'+city.name+
    '<strong>'+format(city.values[hourIndex])+'</strong></article>').join("");
  $("caption").textContent = active.length ? day+" · "+hour+" IST selected" : "Select at least one city.";
  $("table").innerHTML = active.length ? '<thead><tr><th scope="col">Time (IST)</th>'+
    active.map(({name})=>'<th scope="col">'+name+'</th>').join("")+'</tr></thead><tbody>'+
    hours.map((label,i)=>'<tr><th scope="row">'+label+'</th>'+
      series.map(city=>'<td>'+format(city.values[i])+'</td>').join("")+'</tr>').join("")+'</tbody>' : "";
  const all = series.flatMap(city=>city.values).filter(Number.isFinite);
  const chart = $("chart");
  if (!all.length) {
    chart.innerHTML = '<title id="chart-title">No temperatures to plot</title>';
    chart.hidden = true;
    return;
  }
  chart.hidden = false;
  const low = Math.floor((Math.min(...all)-1)/5)*5;
  const high = Math.ceil((Math.max(...all)+1)/5)*5;
  const x = i => 60+i*686/23, y = t => 270-(t-low)*244/(high-low);
  let svg = '<title id="chart-title">Hourly temperatures in degrees Celsius for '+day+'</title>';
  for(let t=low;t<=high;t+=5) svg += '<line x1="60" x2="746" y1="'+y(t)+'" y2="'+y(t)+'" stroke="#d7e2d8"/><text x="49" y="'+(y(t)+4)+'" text-anchor="end">'+t+'°</text>';
  for(const i of [0,4,8,12,16,20,23]) svg += '<text x="'+x(i)+'" y="295" text-anchor="middle">'+hours[i]+'</text>';
  svg += '<line x1="'+x(hourIndex)+'" x2="'+x(hourIndex)+'" y1="26" y2="270" stroke="#648179" stroke-dasharray="4 4"/>';
  for(const city of series) {
    const path = city.values.map((value,i) => !Number.isFinite(value) ? "" :
      (Number.isFinite(city.values[i-1]) ? "L" : "M")+x(i)+","+y(value)).join(" ");
    svg += '<path d="'+path+'" fill="none" stroke="'+city.color+'" stroke-width="3"/>';
    const value = city.values[hourIndex];
    if(Number.isFinite(value)) svg += '<circle cx="'+x(hourIndex)+'" cy="'+y(value)+'" r="5" fill="'+city.color+'" stroke="white"><title>'+city.name+' '+format(value)+'</title></circle>';
  }
  chart.innerHTML = svg;
}
load();

