![Factory Signal — connectivity-first manufacturing analytics](assets/banner.svg)

<p align="center">
<a href="#run-locally">Run the dashboard</a> ·
<a href="reports/research_paper.md">Research paper</a> ·
<a href="reports/executive_summary.md">Executive brief</a> ·
<a href="reports/figures.html">Interactive figures</a>
</p>

# Impact of 6G Network Performance on Manufacturing Efficiency in Smart Factories

**Factory Signal** is an interactive Streamlit observatory for exploring network performance and manufacturing outcomes. It pairs a polished dashboard with an auditable analysis of **100,000 observations from 50 machines**.

> **Evidence first:** this is an unofficial historical dataset with unverified provenance. The CSV does not establish that a 6G network was measured. Findings are observational; no causal claim, network SLA, or engineering tolerance is asserted.

## What you can explore

| Workspace | Questions it helps answer |
| :--- | :--- |
| **Network overview** | How do latency, loss and relative network quality vary? |
| **Efficiency & output** | Do efficiency shares and throughput differ across latency bands? |
| **Quality & errors** | Are packet loss, defects and operational errors associated? |
| **Operation modes** | How do Active, Idle and Maintenance observations compare? |
| **Insights & research** | How are KPIs defined, and what can the evidence support? |

Filter by date window, time of day, machine, operation mode, efficiency class and network quality. Upload a compatible CSV, inspect the validation audit, and download filtered observations or the research deliverables.

![Factory Signal dashboard showing network trends, quality bands and filters](assets/dashboard-preview.png)

## What the supplied data says

- **77.825%** of observations are labelled Low efficiency; **2.986%** are High.
- Adjusted latency–throughput slope: **−0.0103 units/hour per ms**, 95% machine-clustered interval **[−0.0683, 0.0478]**.
- Adjusted loss–throughput slope: **−0.6485 units/hour per loss percentage point**, interval **[−1.1784, −0.1186]**. This is a small exploratory association, with an uncorrected p-value of 0.0165 across multiple comparisons.
- Adding network measurements to mechanical controls changes held-out throughput RMSE from **130.7186 to 130.7108 units/hour**: negligible predictive improvement.
- **No validated tolerance breakpoint is established.** The proposed strong causal conclusion is not supported by this dataset.

Full coefficients, uncertainty, caveats and recommendations are in the [research paper](reports/research_paper.md).

## Run locally

Use **Python 3.11**. From the repository root:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit. This dashboard computes on CSV snapshots; it is not connected to a live factory feed.

## Reproduce the analysis

```bash
python -m src.research
pip install -r requirements-dev.txt
python -m pytest -q
ty check app.py src tests
```

The research command regenerates summary tables, adjusted estimates, temporal validation, audit metadata, an interactive HTML figure collection, the paper, and the executive brief. Download `reports/figures.html` and open it in a browser; it embeds Plotly and works offline. GitHub displays its source rather than running it.

## Data contract

The bundled CSV is at `data/Group_Manufacturing.csv`. It contains the requested 14 fields; the actual time column is **Timestamp** (the loader also accepts **Time**). Dates are `DD-MM-YYYY`, times `HH:MM:SS`. Percentages use 0–100 units; the maintenance score uses 0–1. Invalid rows and exact duplicates are counted and excluded without imputation. Uploaded files require the same fields; extra columns are preserved.

Relative quality bands use full-source terciles, fixed across filters. The stability KPI is a **custom health proxy**, not an industry index or packet-jitter measurement. Filtering on efficiency conditions on the outcome; retain all classes for population comparisons. Report downloads always refer to the bundled source, even when the dashboard is filtered or a new CSV is uploaded.

## Deploy

The app is ready for [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app): connect this repository, choose `main`, set the entrypoint to `app.py`, and use Python 3.11. Dependencies are in `requirements.txt`. No secrets are required. **A public hosted instance has not been provisioned by this repository.**

## Repository map

```text
app.py                  Interactive dashboard
src/analytics.py        Validation, reference bands, KPIs and aggregations
src/research.py         Reproducible statistical analysis and report generation
data/                   User-provided CSV and provenance notes
reports/                Research paper, executive brief, tables and figures
tests/                  Calculation, data-quality and UI regression checks
assets/                 Visual identity and dashboard preview
profile/                Copy of the GitHub profile README
.github/workflows/      Automated validation
```

## Scope and provenance

Prepared by **Ansh Patel** as an educational research project. The user supplied the dataset and requested its inclusion; no redistribution licence or acquisition metadata was provided. No licence for third-party data is implied. This project does not claim endorsement or affiliation with Thales, Unified Mentor or ITU. See [data provenance](data/README.md).

The [ITU IMT-2030 programme](https://www.itu.int/imt-2030/) supplies the 6G research context; it does not validate these records.
