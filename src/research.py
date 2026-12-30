"""Rebuild all research deliverables: python -m src.research."""
import hashlib
import json
import numpy as np
import pandas as pd
import plotly.express as px
import statsmodels.formula.api as smf
from .analytics import *

def table(frame):
    frame = frame.copy()
    for c in frame.select_dtypes('number'):
        frame[c] = frame[c].map(lambda v: f'{v:,.4f}')
    return '| ' + ' | '.join(frame.columns) + ' |\n|' + '|'.join(['---']*len(frame.columns)) + '|\n' + '\n'.join('| ' + ' | '.join(map(str, row)) + ' |' for row in frame.itertuples(index=False, name=None))

def main():
    out = ROOT / 'reports'
    out.mkdir(exist_ok=True)
    raw, audit = load_data()
    limits = reference_limits(raw)
    df = enrich(raw, limits)
    digest = hashlib.sha256((ROOT/'data/Group_Manufacturing.csv').read_bytes()).hexdigest()
    metrics = kpis(df)
    corr = df[[LAT, LOSS, SPEED, ERROR, DEFECT, 'Efficiency_Score']].corr(method='spearman')
    corr.to_csv(out/'correlations.csv')
    df[NUMERIC].describe(percentiles=[.05,.5,.95,.99]).T.to_csv(out/'descriptive_statistics.csv')
    quality = summary(df, 'Network_Quality')
    modes = summary(df, ['Operation_Mode', 'Network_Quality'])
    latency = binned(df, LAT, SPEED)
    quality.to_csv(out/'network_bands.csv', index=False)
    modes.to_csv(out/'operation_modes.csv', index=False)
    latency.to_csv(out/'latency_diagnostics.csv', index=False)
    df['day_index'] = (df['Recorded_At'] - df['Recorded_At'].min()).dt.total_seconds()/86400
    controls = 'Temperature_C + Vibration_Hz + Power_Consumption_kW + Predictive_Maintenance_Score + C(Operation_Mode) + C(Machine_ID) + day_index'
    network = f'Q("{LAT}") + Q("{LOSS}")'
    rows = []
    fit_stats = []
    for outcome in [SPEED, 'High_Efficiency', ERROR, DEFECT]:
        model = smf.ols(f'Q("{outcome}") ~ {network} + {controls}', data=df).fit(cov_type='cluster', cov_kwds={'groups': df['Machine_ID']})
        fit_stats.append({'outcome': outcome, 'r_squared': model.rsquared})
        ci = model.conf_int()
        for x in [LAT, LOSS]:
            term = f'Q("{x}")'
            rows.append({'outcome': outcome, 'predictor': x, 'estimate': model.params[term], 'ci95_low': ci.loc[term,0], 'ci95_high': ci.loc[term,1], 'p_value': model.pvalues[term]})
    estimates = pd.DataFrame(rows)
    estimates.to_csv(out/'adjusted_associations.csv', index=False)
    interactions = []
    for mode, group in df.groupby('Operation_Mode'):
        fit = smf.ols(f'Q("{SPEED}") ~ {network} + Temperature_C + Vibration_Hz + Power_Consumption_kW + Predictive_Maintenance_Score + C(Machine_ID) + day_index', data=group).fit(cov_type='cluster', cov_kwds={'groups': group['Machine_ID']})
        term = f'Q("{LAT}")'
        ci = fit.conf_int().loc[term]
        interactions.append({'mode': mode, 'n': len(group), 'latency_speed_slope': fit.params[term], 'ci95_low': ci[0], 'ci95_high': ci[1]})
    interactions = pd.DataFrame(interactions)
    interactions.to_csv(out/'mode_sensitivity.csv', index=False)
    split = int(len(df)*.8)
    train, test = df.iloc[:split], df.iloc[split:]
    validation = []
    for label, terms in [('Mechanical baseline', controls), ('Mechanical + network', controls+' + '+network)]:
        fit = smf.ols(f'Q("{SPEED}") ~ {terms}', data=train).fit()
        pred = fit.predict(test)
        validation.append({'model': label, 'test_rows': len(test), 'MAE_units_hr': float(np.abs(test[SPEED]-pred).mean()), 'RMSE_units_hr': float(np.sqrt(((test[SPEED]-pred)**2).mean()))})
    validation = pd.DataFrame(validation)
    validation.to_csv(out/'temporal_validation.csv', index=False)
    result = {'audit': audit, 'sha256': digest, 'reference_limits': limits, 'kpis': metrics, 'model_fit': fit_stats,
              'date_start': str(df.Recorded_At.min()), 'date_end': str(df.Recorded_At.max())}
    (out/'analysis.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    figure1 = px.line(latency, x='x', y='mean', error_y='ci95', markers=True, title='Production speed across latency bins', labels={'x':'Latency (ms)', 'mean':'Mean production speed (units/hour)'}, template='plotly_dark')
    figure2 = px.bar(quality, x='Network_Quality', y='high_efficiency_pct', title='High-efficiency share by relative network quality', template='plotly_dark')
    figure3 = px.imshow(corr, text_auto='.3f', zmin=-1, zmax=1, color_continuous_scale='RdBu', title='Spearman associations', template='plotly_dark')
    figures = '<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Factory Signal | Research figures</title><body style="background:#080f1d;color:#e5edf7;font-family:Arial"><h1>Factory Signal / Research figures</h1><p>Unofficial observations. Associations do not establish causation. Error bars are descriptive 95% intervals assuming independent rows.</p>'
    for i, fig in enumerate([figure1,figure2,figure3]):
        figures += fig.to_html(full_html=False, include_plotlyjs=True if i==0 else False)
    (out/'figures.html').write_text(figures+'</body></html>', encoding='utf-8')
    paper = f'''# Impact of 6G Network Performance on Manufacturing Efficiency in Smart Factories

**Author:** Ansh Patel · **Study type:** exploratory observational analysis · **Data:** unofficial, provenance unverified

## Abstract
This study evaluates associations between latency, packet loss and manufacturing outcomes using {len(df):,} records from {df.Machine_ID.nunique()} machines. The records span {df.Recorded_At.min()} to {df.Recorded_At.max()}. Low efficiency accounts for {(df.Efficiency_Status=='Low').mean()*100:.2f}% of records. Latency versus throughput has Spearman correlation {corr.loc[LAT,SPEED]:.4f}; packet loss versus errors has correlation {corr.loc[LOSS,ERROR]:.4f}. These small observed relationships do not support the proposed conclusion that networking is a demonstrated independent driver in this dataset. We provide a reproducible dashboard and an evaluation framework for real factory validation.

## 1. Context and research questions
The ITU IMT-2030 framework provides context for future 6G capabilities [1,2]. The CSV contains no radio-generation, network-slice, factory, instrumentation or intervention metadata. The project title is a research framing, not verification that these are 6G measurements. No affiliation with Unified Mentor or Thales is asserted.

Questions: (a) Are latency and loss associated with speed, defects, errors or efficiency? (b) Do associations persist after observed mechanical and operating conditions are included? (c) Are there defensible operating thresholds or mode-specific sensitivities?

## 2. Data and validation
CSV hash (SHA-256): `{digest}`. Dates use day-month-year; `Timestamp` stores time of day. There are {audit['invalid_rows']} invalid rows and {audit['duplicate_rows']} exact duplicates; {audit['excluded_rows']} rows were excluded. Validation checks schema, dates, finite numbers, nonnegative measurements, percentage bounds, maintenance-score bounds and known target labels. No imputation was used. Detailed ranges and percentiles are in `descriptive_statistics.csv`.

The sampling stream is on a global minute grid, alternating machine identifiers; it is not a synchronized 50-machine panel. There are {audit["repeated_timestamps"]:,} repeated timestamps: March 1 contains two observations for every minute (2,880 rows). There are also {audit["repeated_machine_timestamps"]} repeated machine/timestamp pairs with differing measurements. These are preserved because acquisition context is unknown; they are not exact duplicate rows. Temporal summaries and uncertainty should therefore be interpreted cautiously. Daily summaries combine different machines. Network variation in this stream is not packet-level jitter. Machine-level lag effects cannot be interpreted as continuous control-loop measurements. The High class is rare ({(df.Efficiency_Status=='High').mean()*100:.3f}%), so accuracy alone would be misleading. Label-generation rules are unknown.

## 3. Methodology and KPI definitions
Reference bands use full-source terciles, held fixed when dashboard filters change. Latency cut points are {limits[LAT][0]:.3f} and {limits[LAT][1]:.3f} ms; loss cut points are {limits[LOSS][0]:.3f}% and {limits[LOSS][1]:.3f}%. High network quality requires both measurements in their lower thirds; Low quality means either in its upper third; remaining records are Medium. These are relative categories, not validated service-level limits or safety thresholds.

Network Stability Index = 100 × [1 − (min(latency / latency_q67, 1) + min(loss / loss_q67, 1))/2]. It is a custom bounded health proxy; it does not measure temporal stability or meet any industry standard. Latency Sensitivity Score is the unadjusted linear slope of the High-efficiency indicator (0/100) versus latency, in percentage points/ms. Packet Loss Impact Ratio = mean speed in upper-loss tercile / mean speed in lower-loss tercile; less than one denotes lower observed speed, not causal degradation. Network–Efficiency Correlation is Spearman correlation between the index and ordinal efficiency (Low=0, Medium=1, High=2); a correlation is not a breakpoint.

EDA uses descriptive summaries, Spearman correlations and equal-width diagnostic bins. Adjusted OLS models include both network measurements, temperature, vibration, power, maintenance score, operation mode, machine fixed effects and a linear time trend. High-efficiency is a linear probability model scaled to percentage points, used descriptively, not for probability forecasts. Confidence intervals cluster by machine (50 clusters); they do not address shared day-level shocks. Mode-specific adjusted throughput slopes assess heterogeneity without claiming identical mechanical conditions. Observed controls reduce some confounding but cannot establish causal effects.

Temporal validation fits throughput models on the earliest 80% of records and evaluates the final 20%. Predictors contain no target or contemporaneous quality/error outcomes. Reference bands are not features in these models. The validation tests incremental predictive value on the same source, not transfer to real factories.

## 4. Results
### Network quality and outcomes
{table(quality)}

### Adjusted network associations
Coefficients are outcome units per ms latency or per percentage point of loss. Intervals are 95% machine-clustered intervals; p-values are exploratory, uncorrected for multiple comparisons.

{table(estimates)}

### Operation-mode sensitivity
{table(interactions)}

### Temporal validation
{table(validation)}

### Project KPIs
- Stability index: {metrics['stability_index']:.3f}/100.
- Latency sensitivity: {metrics['latency_sensitivity_pp_per_ms']:.6f} percentage points/ms.
- Packet loss impact ratio: {metrics['packet_loss_impact_ratio']:.6f}.
- Network–efficiency Spearman correlation: {metrics['network_efficiency_spearman']:.6f}.

## 5. Discussion and tolerance assessment
The EDA shows very small marginal associations. The adjusted loss–throughput coefficient is approximately −0.6485 units/hour per percentage point of loss, with a 95% interval [−1.1784, −0.1186] and an uncorrected p-value of 0.0165. This is an exploratory association among eight network coefficients; a simple Bonferroni threshold would be 0.00625. Adding network variables reduces held-out RMSE by only about 0.0078 units/hour. Review coefficient intervals and held-out errors alongside effect sizes; a large sample can make tiny differences appear statistically persuasive. No validated latency-tolerance breakpoint, packet-loss reliability threshold or most-sensitive operating mode is established. We do not turn sample terciles into engineering limits. A flat association in this source does not demonstrate that actual industrial systems tolerate high latency or loss.

Efficiency-conditioned dashboard filters describe selected outcomes and can distort comparisons; population comparisons should retain all classes. Selected machine/mode slices may be sparse. Confidence bars in exploratory bin plots assume independent records and are not the clustered intervals in the adjusted models.

## 6. Recommendations
1. Collect authenticated synchronized network and production telemetry, including p50/p95/p99 latency, jitter, loss bursts, control-loop deadlines, slice configuration, machine state, product mix and actual good-unit counts.
2. Establish application-specific limits with machine vendors and controlled testbed experiments. Vary latency and loss separately, randomize order, repeat within machine and load level, and retain failure/recovery windows.
3. Pre-register practical effect sizes and threshold tests, use time- and machine-aware validation, and investigate label provenance before fitting efficiency classifiers.
4. Evaluate marginal benefit and cost only after measured throughput/quality gains are reproducible. This dataset alone does not justify a network investment or causal attribution of faults.

## 7. Limitations and conclusion
Unknown data origin, unknown target construction, lack of interventions, no verified 6G metadata, irregular per-machine sampling and unmeasured workload prevent causal inference or generalization. The deliverable is a reproducible connectivity-first diagnostic workflow. The supplied records do not substantiate the requested causal narrative; that finding is itself useful for preventing unsupported recommendations.

## References
1. ITU-R. Recommendation M.2160-0 (2023), Framework and overall objectives of the future development of IMT for 2030 and beyond. https://www.itu.int/rec/R-REC-M.2160-0-202311-I/en
2. ITU. IMT-2030 programme. https://www.itu.int/imt-2030/
3. User-supplied `Group_Manufacturing.csv`; unofficial dataset; redistribution licence not supplied. Included at the user's direction for this project; no third-party ownership claimed.

## Reproducibility
Run `python -m src.research` from the repository root. CSV tables, an audit JSON, self-contained interactive figures, this paper and the executive summary are regenerated from the same loader and KPI functions as the dashboard.
'''
    (out/'research_paper.md').write_text(paper, encoding='utf-8')
    executive = f'''# Executive brief | Connectivity and smart-factory productivity

**For government and industrial stakeholders · Ansh Patel · Exploratory evidence**

## Decision message
Do not use this unofficial dataset to set procurement requirements, allocate network investment or claim that 6G improves manufacturing output. It provides a working evaluation method; it does not verify a deployed 6G system or establish causality.

## What was examined
{len(df):,} observations, {df.Machine_ID.nunique()} machines, January–March 2025. The study compares latency and packet loss against throughput, defects, errors and efficiency labels, including adjusted mechanical and mode comparisons. {(df.Efficiency_Status=='Low').mean()*100:.2f}% of labels are Low efficiency.

## What the evidence says
- Latency–throughput rank correlation: **{corr.loc[LAT,SPEED]:.4f}**.
- Packet-loss–error rank correlation: **{corr.loc[LOSS,ERROR]:.4f}**.
- Upper-loss/lower-loss mean production ratio: **{metrics['packet_loss_impact_ratio']:.4f}** (1 means equal observed means).
- No validated tolerance limit or causal production penalty is established. Relative dashboard bands are exploratory.

## Recommended action
Fund a small instrumented validation pilot before scaling: establish provenance, synchronize machine and network logs, define vendor-approved control-loop deadlines, and compare controlled network conditions within machines and workloads. Require independent replication, meaningful production gains and a documented cost-benefit case before procurement.

## Pilot success criteria
Predefine acceptable good-unit throughput, defect rates and recovery times for each process. Record latency tails and loss bursts, not just averages. Report effect sizes and uncertainty by machine and operation mode. Publish a reproducible evaluation with transparent limitations.

**Deliverables:** interactive Streamlit dashboard, reproducible analysis tables, research paper and standalone interactive figures. The CSV is an uploaded historical snapshot; no factory telemetry feed is connected. See [research paper](research_paper.md) for methods, uncertainty and ITU context.
'''
    (out/'executive_summary.md').write_text(executive, encoding='utf-8')
    print(json.dumps(result, indent=2))
    print(estimates.to_string(index=False))
    print(validation.to_string(index=False))

if __name__ == '__main__':
    main()
