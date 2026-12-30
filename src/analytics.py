"""Shared, deterministic calculations used by the dashboard and research report."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import linregress

ROOT = Path(__file__).resolve().parents[1]
LAT = 'Network_Latency_ms'
LOSS = 'Packet_Loss_%'
SPEED = 'Production_Speed_units_per_hr'
DEFECT = 'Quality_Control_Defect_Rate_%'
ERROR = 'Error_Rate_%'
NUMERIC = ['Temperature_C', 'Vibration_Hz', 'Power_Consumption_kW', LAT, LOSS,
           DEFECT, SPEED, 'Predictive_Maintenance_Score', ERROR]
CLASSES = ['High', 'Medium', 'Low']

def load_data(source=ROOT / 'data/Group_Manufacturing.csv'):
    raw = pd.read_csv(source)
    if 'Timestamp' not in raw and 'Time' in raw:
        raw = raw.rename(columns={'Time': 'Timestamp'})
    required = ['Date', 'Timestamp', 'Machine_ID', 'Operation_Mode', 'Efficiency_Status', *NUMERIC]
    missing = sorted(set(required) - set(raw.columns))
    if missing:
        raise ValueError('Missing required columns: ' + ', '.join(missing))
    df = raw.copy()
    df['Recorded_At'] = pd.to_datetime(df['Date'].astype(str) + ' ' + df['Timestamp'].astype(str),
                                     format='%d-%m-%Y %H:%M:%S', errors='coerce')
    for c in NUMERIC:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    invalid = df[required + ['Recorded_At']].isna().any(axis=1)
    invalid |= ~np.isfinite(df[NUMERIC]).all(axis=1)
    invalid |= (df[[LAT, LOSS, SPEED, ERROR, DEFECT, 'Vibration_Hz', 'Power_Consumption_kW']] < 0).any(axis=1)
    invalid |= (df[[LOSS, ERROR, DEFECT]] > 100).any(axis=1)
    invalid |= ~df['Predictive_Maintenance_Score'].between(0, 1)
    invalid |= ~df['Efficiency_Status'].isin(CLASSES)
    duplicates = df.duplicated(subset=required)
    audit = {'source_rows': len(raw), 'invalid_rows': int(invalid.sum()),
             'duplicate_rows': int(duplicates.sum()), 'excluded_rows': int((invalid | duplicates).sum())}
    df = df.loc[~(invalid | duplicates)].sort_values('Recorded_At').copy()
    if df.empty:
        raise ValueError('No valid observations remain after validation.')
    df['High_Efficiency'] = (df['Efficiency_Status'] == 'High').astype(float) * 100
    df['Efficiency_Score'] = df['Efficiency_Status'].map({'Low': 0, 'Medium': 1, 'High': 2})
    audit['retained_rows'] = len(df)
    audit['repeated_timestamps'] = int(df['Recorded_At'].duplicated().sum())
    audit['repeated_machine_timestamps'] = int(df.duplicated(['Machine_ID', 'Recorded_At']).sum())
    return df, audit

def reference_limits(df):
    return {c: tuple(float(x) for x in df[c].quantile([1/3, 2/3])) for c in [LAT, LOSS]}

def enrich(df, limits):
    out = df.copy()
    # Worst of the latency/loss tiers; fixed full-source cut points across filters.
    tiers = []
    burdens = []
    for c in [LAT, LOSS]:
        lo, hi = limits[c]
        tiers.append(np.where(out[c] <= lo, 0, np.where(out[c] <= hi, 1, 2)))
        burdens.append(np.clip(out[c] / hi, 0, 1) if hi > 0 else np.zeros(len(out)))
    out['Network_Quality'] = np.array(['High', 'Medium', 'Low'])[np.maximum(*tiers)]
    out['Stability_Index'] = 100 * (1 - (burdens[0] + burdens[1]) / 2)
    out['Latency_Band'] = pd.cut(out[LAT], [-np.inf, *limits[LAT], np.inf], labels=['Lower', 'Middle', 'Upper'])
    out['Loss_Band'] = pd.cut(out[LOSS], [-np.inf, *limits[LOSS], np.inf], labels=['Lower', 'Middle', 'Upper'])
    return out

def slope(df, x=LAT, y='High_Efficiency'):
    if len(df) < 3 or df[x].nunique() < 2:
        return {'estimate': np.nan, 'low': np.nan, 'high': np.nan}
    fit = linregress(df[x], df[y])
    return {'estimate': float(fit.slope), 'low': float(fit.slope - 1.96*fit.stderr),
            'high': float(fit.slope + 1.96*fit.stderr)}

def kpis(df):
    lower = df.loc[df['Loss_Band'] == 'Lower', SPEED].mean()
    upper = df.loc[df['Loss_Band'] == 'Upper', SPEED].mean()
    return {'stability_index': float(df['Stability_Index'].mean()),
            'latency_sensitivity_pp_per_ms': slope(df)['estimate'],
            'packet_loss_impact_ratio': float(upper / lower) if pd.notna(lower) and lower != 0 else np.nan,
            'network_efficiency_spearman': float(df['Stability_Index'].corr(df['Efficiency_Score'], method='spearman'))
                if df['Stability_Index'].nunique() > 1 and df['Efficiency_Score'].nunique() > 1 else np.nan}

def summary(df, by):
    return df.groupby(by, observed=True).agg(observations=(LAT, 'size'), latency_ms=(LAT, 'mean'),
        packet_loss_pct=(LOSS, 'mean'), high_efficiency_pct=('High_Efficiency', 'mean'),
        speed_units_hr=(SPEED, 'mean'), error_pct=(ERROR, 'mean'), defect_pct=(DEFECT, 'mean')).reset_index()

def binned(df, x, y, bins=10):
    if df.empty or df[x].nunique() < 2:
        return pd.DataFrame(columns=['x', 'mean', 'n', 'ci95'])
    groups = pd.cut(df[x], bins=bins, duplicates='drop')
    out = df.groupby(groups, observed=True).agg(x=(x, 'mean'), mean=(y, 'mean'), n=(y, 'size'), sd=(y, 'std')).reset_index(drop=True)
    out['ci95'] = 1.96 * out['sd'] / np.sqrt(out['n'])
    return out
