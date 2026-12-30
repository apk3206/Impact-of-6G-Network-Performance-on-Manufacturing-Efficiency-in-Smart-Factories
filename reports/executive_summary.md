# Executive brief | Connectivity and smart-factory productivity

**For government and industrial stakeholders · Ansh Patel · Exploratory evidence**

## Decision message
Do not use this unofficial dataset to set procurement requirements, allocate network investment or claim that 6G improves manufacturing output. It provides a working evaluation method; it does not verify a deployed 6G system or establish causality.

## What was examined
100,000 observations, 50 machines, January–March 2025. The study compares latency and packet loss against throughput, defects, errors and efficiency labels, including adjusted mechanical and mode comparisons. 77.83% of labels are Low efficiency.

## What the evidence says
- Latency–throughput rank correlation: **-0.0011**.
- Packet-loss–error rank correlation: **-0.0024**.
- Upper-loss/lower-loss mean production ratio: **0.9923** (1 means equal observed means).
- No validated tolerance limit or causal production penalty is established. Relative dashboard bands are exploratory.

## Recommended action
Fund a small instrumented validation pilot before scaling: establish provenance, synchronize machine and network logs, define vendor-approved control-loop deadlines, and compare controlled network conditions within machines and workloads. Require independent replication, meaningful production gains and a documented cost-benefit case before procurement.

## Pilot success criteria
Predefine acceptable good-unit throughput, defect rates and recovery times for each process. Record latency tails and loss bursts, not just averages. Report effect sizes and uncertainty by machine and operation mode. Publish a reproducible evaluation with transparent limitations.

**Deliverables:** interactive Streamlit dashboard, reproducible analysis tables, research paper and standalone interactive figures. The CSV is an uploaded historical snapshot; no factory telemetry feed is connected. See [research paper](research_paper.md) for methods, uncertainty and ITU context.
