# Impact of 6G Network Performance on Manufacturing Efficiency in Smart Factories

**Author:** Ansh Patel · **Study type:** exploratory observational analysis · **Data:** unofficial, provenance unverified

## Abstract
This study evaluates associations between latency, packet loss and manufacturing outcomes using 100,000 records from 50 machines. The records span 2025-01-01 00:00:00 to 2025-03-10 10:39:00. Low efficiency accounts for 77.83% of records. Latency versus throughput has Spearman correlation -0.0011; packet loss versus errors has correlation -0.0024. These small observed relationships do not support the proposed conclusion that networking is a demonstrated independent driver in this dataset. We provide a reproducible dashboard and an evaluation framework for real factory validation.

## 1. Context and research questions
The ITU IMT-2030 framework provides context for future 6G capabilities [1,2]. The CSV contains no radio-generation, network-slice, factory, instrumentation or intervention metadata. The project title is a research framing, not verification that these are 6G measurements. No affiliation with Unified Mentor or Thales is asserted.

Questions: (a) Are latency and loss associated with speed, defects, errors or efficiency? (b) Do associations persist after observed mechanical and operating conditions are included? (c) Are there defensible operating thresholds or mode-specific sensitivities?

## 2. Data and validation
CSV hash (SHA-256): `060052a2975034c1d424fdf50089e6d94a5db736eb85f35cda0e0b907ff988af`. Dates use day-month-year; `Timestamp` stores time of day. There are 0 invalid rows and 0 exact duplicates; 0 rows were excluded. Validation checks schema, dates, finite numbers, nonnegative measurements, percentage bounds, maintenance-score bounds and known target labels. No imputation was used. Detailed ranges and percentiles are in `descriptive_statistics.csv`.

The sampling stream is on a global minute grid, alternating machine identifiers; it is not a synchronized 50-machine panel. There are 1,440 repeated timestamps: March 1 contains two observations for every minute (2,880 rows). There are also 28 repeated machine/timestamp pairs with differing measurements. These are preserved because acquisition context is unknown; they are not exact duplicate rows. Temporal summaries and uncertainty should therefore be interpreted cautiously. Daily summaries combine different machines. Network variation in this stream is not packet-level jitter. Machine-level lag effects cannot be interpreted as continuous control-loop measurements. The High class is rare (2.986%), so accuracy alone would be misleading. Label-generation rules are unknown.

## 3. Methodology and KPI definitions
Reference bands use full-source terciles, held fixed when dashboard filters change. Latency cut points are 17.474 and 33.653 ms; loss cut points are 1.658% and 3.325%. High network quality requires both measurements in their lower thirds; Low quality means either in its upper third; remaining records are Medium. These are relative categories, not validated service-level limits or safety thresholds.

Network Stability Index = 100 × [1 − (min(latency / latency_q67, 1) + min(loss / loss_q67, 1))/2]. It is a custom bounded health proxy; it does not measure temporal stability or meet any industry standard. Latency Sensitivity Score is the unadjusted linear slope of the High-efficiency indicator (0/100) versus latency, in percentage points/ms. Packet Loss Impact Ratio = mean speed in upper-loss tercile / mean speed in lower-loss tercile; less than one denotes lower observed speed, not causal degradation. Network–Efficiency Correlation is Spearman correlation between the index and ordinal efficiency (Low=0, Medium=1, High=2); a correlation is not a breakpoint.

EDA uses descriptive summaries, Spearman correlations and equal-width diagnostic bins. Adjusted OLS models include both network measurements, temperature, vibration, power, maintenance score, operation mode, machine fixed effects and a linear time trend. High-efficiency is a linear probability model scaled to percentage points, used descriptively, not for probability forecasts. Confidence intervals cluster by machine (50 clusters); they do not address shared day-level shocks. Mode-specific adjusted throughput slopes assess heterogeneity without claiming identical mechanical conditions. Observed controls reduce some confounding but cannot establish causal effects.

Temporal validation fits throughput models on the earliest 80% of records and evaluates the final 20%. Predictors contain no target or contemporaneous quality/error outcomes. Reference bands are not features in these models. The validation tests incremental predictive value on the same source, not transfer to real factories.

## 4. Results
### Network quality and outcomes
| Network_Quality | observations | latency_ms | packet_loss_pct | high_efficiency_pct | speed_units_hr | error_pct | defect_pct |
|---|---|---|---|---|---|---|---|
| High | 11,163.0000 | 9.3479 | 0.8278 | 2.8577 | 277.9350 | 7.5235 | 5.0581 |
| Low | 55,598.0000 | 32.0596 | 3.1557 | 2.9893 | 275.5478 | 7.5021 | 5.0021 |
| Medium | 33,239.0000 | 20.1198 | 1.9451 | 3.0236 | 275.8548 | 7.5009 | 5.0034 |

### Adjusted network associations
Coefficients are outcome units per ms latency or per percentage point of loss. Intervals are 95% machine-clustered intervals; p-values are exploratory, uncorrected for multiple comparisons.

| outcome | predictor | estimate | ci95_low | ci95_high | p_value |
|---|---|---|---|---|---|
| Production_Speed_units_per_hr | Network_Latency_ms | -0.0103 | -0.0683 | 0.0478 | 0.7290 |
| Production_Speed_units_per_hr | Packet_Loss_% | -0.6485 | -1.1784 | -0.1186 | 0.0165 |
| High_Efficiency | Network_Latency_ms | -0.0034 | -0.0111 | 0.0044 | 0.3938 |
| High_Efficiency | Packet_Loss_% | 0.0488 | -0.0167 | 0.1144 | 0.1443 |
| Error_Rate_% | Network_Latency_ms | -0.0000 | -0.0018 | 0.0018 | 0.9913 |
| Error_Rate_% | Packet_Loss_% | -0.0070 | -0.0262 | 0.0122 | 0.4739 |
| Quality_Control_Defect_Rate_% | Network_Latency_ms | -0.0009 | -0.0020 | 0.0002 | 0.1122 |
| Quality_Control_Defect_Rate_% | Packet_Loss_% | -0.0098 | -0.0205 | 0.0008 | 0.0707 |

### Operation-mode sensitivity
| mode | n | latency_speed_slope | ci95_low | ci95_high |
|---|---|---|---|---|
| Active | 70,054.0000 | 0.0130 | -0.0658 | 0.0917 |
| Idle | 20,057.0000 | -0.1224 | -0.2557 | 0.0110 |
| Maintenance | 9,889.0000 | 0.0655 | -0.1015 | 0.2324 |

### Temporal validation
| model | test_rows | MAE_units_hr | RMSE_units_hr |
|---|---|---|---|
| Mechanical baseline | 20,000.0000 | 113.6778 | 130.7186 |
| Mechanical + network | 20,000.0000 | 113.6684 | 130.7108 |

### Project KPIs
- Stability index: 32.798/100.
- Latency sensitivity: -0.003323 percentage points/ms.
- Packet loss impact ratio: 0.992297.
- Network–efficiency Spearman correlation: 0.000805.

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
