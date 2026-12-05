# 🛒 South African Retail Sales: an analytics engineering project with dbt

![Retail sales pipeline](https://github.com/Khoro2001/sa-retail-sales-dbt/actions/workflows/pipeline.yml/badge.svg)
![dbt](https://img.shields.io/badge/dbt-Core-FF694B)
![DuckDB](https://img.shields.io/badge/DuckDB-warehouse-FFF000)
![Power BI](https://img.shields.io/badge/Power%20BI-Report%20as%20code-F2C811)
![License: MIT](https://img.shields.io/badge/License-MIT-green)

### 👉 [Live dashboard](https://khoro2001.github.io/sa-retail-sales-dbt/) · [dbt documentation & lineage](https://khoro2001.github.io/sa-retail-sales-dbt/dbt/index.html)

**How much are South Africans spending in shops, which types of retailer are growing, and how
dependent is retail on the festive season?**

This project turns Statistics South Africa's monthly **retail trade sales** release into a
clean, tested, documented analytics model using **dbt** on a **DuckDB** warehouse. A scheduled
pipeline downloads each new Stats SA release, rebuilds every model, runs **27 data tests**,
publishes the dbt documentation site, and feeds a **Power BI report** and a **live web dashboard**.

![Dashboard](docs/images/dashboard_overview.png)

---

## 📌 The business problem

Retail sales are one of the clearest signals of how households are doing. Retailers, banks,
property owners and economists all use them. But Stats SA publishes the data in a **wide
spreadsheet**: 32 series in one sheet, one column per month since 2002, with store type, price
basis and seasonal adjustment mixed into codes such as `con_S6232_D11`. It's hard to analyse
as it stands.

This project does the analytics engineering work in between: it reshapes, labels, tests and
models the data into tables an analyst or a BI tool can use straight away, and documents every
step.

## 🔎 Key findings (Stats SA release for September 2026)

- **Retail is growing steadily.** Sales were **R127.1 billion** in September 2026, up **2.4% in
  real terms** (after inflation) on September 2025. Real growth has been positive **every month
  since March 2024**, after a weak 2023 (**−1.5%** for the year).
- **General dealers dominate.** Supermarkets and other general dealers take **51%** of all
  retail spending. Clothing and footwear is next at **13%**.
- **Furniture and clothing are the long-term winners.** Over 2016–2025, furniture and appliances
  grew an average of **4.7% a year** in real terms and clothing **3.9%**, against **1.5%** for retail
  overall. Hardware and paint shrank (**−0.5% a year**).
- **Clothing depends most on Christmas.** Clothing and footwear stores make **15% of their annual
  sales in December**, almost double an average month (8.3%). Hardware stores make the least (8.8%).
- **Retail prices have cooled sharply.** Implied retail price inflation peaked at **8.9% in March
  2023** and is now **1.4%**, which is why real growth is close to nominal growth.
- **COVID-19 is clearly visible:** retail fell **6.6%** in 2020 and rebounded **6.2%** in 2021.
  Clothing fell 11.5% and then grew 19.5%.

> Snapshot from the release for September 2026. Figures update automatically with each Stats SA release.

## 🏗️ Architecture

```mermaid
flowchart LR
    A[Stats SA website<br/>P6242.1 ZIP] -->|ingest/download_statssa.py<br/>finds newest release| B[(data/raw<br/>wide CSV)]
    B -->|dbt source| C[staging<br/>unpivot to long]
    C --> D[intermediate<br/>classify series]
    D --> E[marts<br/>facts, dims, KPIs]
    E -->|27 dbt tests| E
    E -->|ingest/export_marts.py| F[(data/marts CSV)]
    F --> G[Web dashboard]
    F --> H[Power BI report]
    E -->|dbt docs generate| I[dbt docs site]
    J[GitHub Actions<br/>weekly] -.runs.-> A
```

## 🧱 The dbt project

![dbt lineage](docs/images/dbt_lineage.png)

| Layer | Model | What it does |
|---|---|---|
| Source | `statssa.retail_trade_sales_wide` | Stats SA's file as published: 32 series × ~300 monthly columns |
| Staging | `stg_statssa__retail_trade_sales` | **Unpivots** the monthly columns into one row per series per month, parses `MO092026`-style column names into dates, drops blanks |
| Intermediate | `int_retail_sales__classified` | Decodes each series code into **retailer type**, **price basis** (current or constant prices) and **adjustment** (actual or seasonally adjusted) |
| Marts | `fct_retail_sales_monthly` | Core fact table: one row per retailer type per month with all four sales measures side by side, plus real and nominal growth, month-on-month growth, an implied price index, retail price inflation and share of total |
| | `dim_retailer_type` | 7 retailer types plus the total, with short display names (from a **seed**) |
| | `dim_month` | Calendar built with a date spine, including festive-season flags |
| | `mart_retail_latest_kpis` | Headline figures for the latest month, including **3-month rolling** and **year-to-date** real growth |
| | `mart_retail_annual` | Complete calendar years: real growth and the share of sales made in December |

**Data tests (27), run on every build:**
- `unique`, `not_null`, `accepted_values` and `relationships` tests on keys and categories
- A custom generic test (`unique_combination`) for composite keys
- **Reconciliation test:** the seven retailer types must add up to Stats SA's published total within 1% every month
- **Freshness test:** fails if the latest month is more than four months old, which catches a silently broken download
- **Sanity test:** sales can never be zero or negative

The full documentation, with every model, column description, the SQL and the lineage graph,
is published at **[the dbt docs site](https://khoro2001.github.io/sa-retail-sales-dbt/dbt/index.html)**.

## ✨ Key features

- **Self-updating ingestion:** Stats SA's file name changes with every release (`..._202609.zip`),
  so the downloader works backwards from the current month until it finds the newest file.
- **ELT with dbt and DuckDB:** raw data lands untouched; all transformation is version-controlled
  SQL in dbt, layered staging → intermediate → marts.
- **Window functions throughout:** year-on-year, month-on-month, rolling 3-month and year-to-date
  growth, and shares of total.
- **Automated documentation:** the dbt docs site is regenerated and published on every run.
- **Weekly CI pipeline:** download → convert → `dbt build` (models + tests) → export → docs → commit.
- **Power BI report as code:** a four-page Power BI Project (TMDL model + PBIR report) generated by Python.
- **Live web dashboard** on GitHub Pages.

## 📊 Dashboard and report

**[Live dashboard](https://khoro2001.github.io/sa-retail-sales-dbt/)**: headline KPIs, real growth
by month, actual vs seasonally adjusted sales, growth and share by retailer type, retail price
inflation, festive-season dependence and an annual growth heatmap. You can filter by retailer type
and period.

**Power BI report** (`powerbi/SARetailSales.pbip`) has four pages: **Overview**, **Retailer types**,
**Prices & seasonality** and **Annual growth** (a matrix of retailer type × year).

![Full dashboard](docs/images/dashboard_full.png)

## Tech stack

| Area | Tools |
|---|---|
| Data source | Statistics South Africa retail trade sales release (P6242.1) |
| Ingestion | Python 3.12 (pandas, requests) |
| Transformation | dbt-core with dbt-duckdb: staging, intermediate and mart models, seeds, generic and singular tests |
| Warehouse | DuckDB |
| Documentation | dbt docs (static site with lineage graph) |
| Automation | GitHub Actions (weekly scheduled run: ingest, build, test, export) |
| Dashboard | HTML, CSS and JavaScript with Chart.js and PapaParse, hosted on GitHub Pages |
| BI | Power BI Project (PBIP): TMDL semantic model, PBIR report, DAX measures |

---

## 📁 Project structure

```
sa-retail-sales-dbt/
├── .github/workflows/pipeline.yml   # Weekly: download → dbt build → export → docs
├── ingest/
│   ├── download_statssa.py   # Finds and downloads the newest Stats SA release
│   ├── convert.py            # Excel → CSV source (keeps Stats SA's layout)
│   └── export_marts.py       # DuckDB marts → CSV for the dashboards
├── dbt/
│   ├── dbt_project.yml
│   ├── models/
│   │   ├── staging/          # stg_statssa__retail_trade_sales + source definition
│   │   ├── intermediate/     # int_retail_sales__classified
│   │   └── marts/            # fct, dims, KPI and annual marts + documentation
│   ├── seeds/retailer_types.csv
│   ├── macros/               # custom generic test, schema naming
│   └── tests/                # reconciliation, freshness and sanity tests
├── data/
│   ├── raw/                  # Stats SA files as downloaded
│   └── marts/                # Exported model outputs
├── powerbi/                  # Power BI Project (TMDL + PBIR) and its generator
└── docs/
    ├── index.html            # Live web dashboard
    ├── dbt/                  # Published dbt documentation site
    └── images/
```

## 🧠 Skills demonstrated

| Area | Where |
|---|---|
| dbt: sources, staging/intermediate/marts layering, seeds, macros | `dbt/` |
| Data testing: generic, custom generic and singular tests; reconciliation and freshness checks | `dbt/models/**/_*.yml`, `dbt/tests/` |
| Advanced SQL: `UNPIVOT`, regex parsing, window functions, date spines | `dbt/models/` |
| Dimensional modelling (facts and dimensions) | `dbt/models/marts/` |
| Documentation as code (dbt docs, column descriptions, lineage) | `dbt/models/**/_*.yml`, `docs/dbt/` |
| Data ingestion from an awkward real-world source | `ingest/` |
| CI/CD with GitHub Actions | `.github/workflows/pipeline.yml` |
| Power BI: DAX, relationships, report-as-code | `powerbi/` |
| Data visualisation (Chart.js) | `docs/index.html` |

## 📚 Data source and disclaimer

[Statistics South Africa, statistical release P6242.1: Retail trade sales](https://www.statssa.gov.za/?page_id=1854&PPN=P6242.1).
Totals are available from January 2002 and retailer-type detail from January 2005. Constant-price
sales measure volumes after removing price changes. This is an independent portfolio project, not affiliated with Stats SA.

## 👤 Author

**Khoro2001** · [GitHub](https://github.com/Khoro2001) · Other projects:
[SA Municipal Finance Health](https://github.com/Khoro2001/sa-municipal-finance-dashboard) ·
[SA Economy Tracker](https://github.com/Khoro2001/sa-economy-tracker)
