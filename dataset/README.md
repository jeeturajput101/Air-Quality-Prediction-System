# Dataset

## air_quality.csv

Bundled **sample** dataset: ~174,000 daily records across **236 cities**
covering every state and union territory of India (all state/UT capitals
plus major cities) for 2023–2024. City ordering is date-major so the
chronological train/test split is leakage-free.

**Important:** this file is synthetically generated demonstration data
(`generate_sample_data.py`) that mimics realistic pollutant ranges. It is
NOT live sensor data. For research-grade work, replace it with a public
dataset such as:

- UCI Air Quality dataset (Italy, hourly)
- CPCB / Central Pollution Control Board releases (India)
- Kaggle "Air Pollution" / city-level AQI datasets

## Columns

| Column        | Unit        | Description            |
|---------------|-------------|------------------------|
| city          | —           | Monitoring city        |
| date          | YYYY-MM-DD  | Observation date       |
| pm25          | µg/m³        | PM2.5 particulate matter |
| pm10          | µg/m³        | PM10 particulate matter  |
| no2           | µg/m³        | Nitrogen dioxide         |
| so2           | µg/m³        | Sulphur dioxide          |
| co            | mg/m³        | Carbon monoxide          |
| o3            | µg/m³        | Ozone                    |
| temperature   | °C          | Ambient temperature      |
| humidity      | %           | Relative humidity        |

## CSV upload format

The upload module accepts any CSV containing the six pollutant columns.
Aliases are supported (case-insensitive): `PM2.5`/`PM2_5` → `pm25`,
`NO2`/`NO_2` → `no2`, `SO2`/`SO_2` → `so2`, `temp` → `temperature`,
`location` → `city`, `datetime` → `timestamp`. Missing values and duplicate
rows are cleaned automatically; uploads missing required pollutant columns
are rejected with a descriptive error.
