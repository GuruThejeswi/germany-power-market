# Germany Power Market & Battery Value Project

An end-to-end analytics pipeline on the German day-ahead electricity market (DE-LU bidding zone), 2021–2025:
how solar and wind growth reshapes prices, what that means for renewable revenues, and where the value for battery storage comes from.

**Stack:** Python (pandas) · DuckDB + SQL · pytest · Git/GitHub · Power BI · *(planned: PuLP optimisation, ENTSO-E API, GitHub Actions)*

## Key findings (2021–2025)

| Year | Renewable share | Baseload price (€/MWh) | Solar capture rate | Negative-price hours | Solar output in negative hours |
|---|---|---|---|---|---|
| 2021 | 41.9 % | 96.85 | 0.78 | 139 | 4.2 % |
| 2022 | 46.7 % | 235.45 | 0.94 | 69 | 1.6 % |
| 2023 | 55.5 % | 95.18 | 0.76 | 301 | 8.3 % |
| 2024 | 58.5 % | 78.51 | 0.59 | 457 | 18.4 % |
| 2025 | 58.9 % | 89.32 | **0.52** | **573** | **24.1 %** |

1. **Solar cannibalisation:** in 2025, solar earned on average only 52 % of the baseload price (€46/MWh vs €89/MWh), down from 78 % in 2021.
2. **Negative prices quadrupled** from 139 hours (2021) to 573 hours (2025); 512 of the 573 fell between 10:00 and 16:59.
3. **Regulatory exposure:** almost a quarter of German solar energy in 2025 was produced in negative-price hours, the periods in which new PV systems receive no EEG payment under §51 EEG (Solarspitzengesetz, since 25 Feb 2025).
4. **Wind is far less affected:** onshore wind capture rate stayed at 0.82–0.87.
5. **Battery opportunity grows:** the average daily 4-hour price spread rose from €80 (2023) to €100/MWh (2025), and days with a spread above €100 doubled (89 → 177).

*Capture rate = volume-weighted price earned by a technology ÷ simple average price. Battery spreads are an upper-bound proxy (no efficiency losses, no charge-before-discharge constraint); Module 4 replaces them with an optimised schedule.*

## Pipeline

```
SMARD CSV exports ──► load_smard.py ──► validate.py ──► kpis.py (DuckDB SQL) ──► reports/tables/*.csv ──► Power BI
   (data/raw)          clean, UTC,        9 quality       capture rates,
                       one table          checks, score   negative hours,
                       (parquet)                           spreads, profiles
```

| Module | Status | What it does |
|---|---|---|
| 1 · `src/load_smard.py` | ✅ | Loads 3 SMARD exports, converts to UTC with correct daylight-saving handling, joins into one hourly table (43,824 rows) |
| 2 · `src/validate.py` | ✅ | 9 data-quality checks (gaps, duplicates, ranges, frozen values, physics checks) → quality score 99.97 % |
| 3 · `src/kpis.py` + `sql/` | ✅ | Market KPIs in DuckDB SQL: yearly and monthly capture rates, negative-price exposure, battery spreads, hourly price profiles |
| 4 · Battery optimisation | ⏳ | Linear programme (PuLP) for 1h/2h/4h batteries, perfect foresight vs forecast |
| 5 · Automation | ⏳ | ENTSO-E API (15-minute prices), GitHub Actions for tests and daily updates |
| 6 · Dashboard v2 | ⏳ | Power BI report on the KPI tables |

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

python src/load_smard.py          # build data/processed/germany_hourly.parquet
python src/validate.py            # data-quality report
python src/kpis.py                # KPI tables -> reports/tables/
python -m pytest                  # run all tests
```

Raw data: download *Actual generation*, *Actual consumption* and *Day-ahead prices* (hourly, 01/01/2021–01/01/2026) from [smard.de](https://www.smard.de/en/downloadcenter/download-market-data) into `data/raw/`.

## Kurzfassung (Deutsch)

Analyse des deutschen Day-Ahead-Strommarkts 2021–2025 mit Python, DuckDB/SQL und Power BI. Der Marktwert von Solarstrom sank 2025 auf 52 % des Durchschnittspreises; die Zahl der Stunden mit negativen Preisen stieg von 139 auf 573. Rund 24 % der Solarerzeugung 2025 fiel in Stunden mit negativen Preisen, also in Zeiten, in denen neue PV-Anlagen nach § 51 EEG keine Vergütung erhalten. Gleichzeitig wachsen die täglichen Preisspreads, die Batteriespeicher nutzen können.

## Data source & licence

Data: **Bundesnetzagentur | SMARD.de**, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Hourly resolution; since 1 Oct 2025 the day-ahead market settles in 15-minute intervals, which hourly averages slightly smooth out.
