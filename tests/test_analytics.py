from io import StringIO
import hashlib
import numpy as np
import pandas as pd
import pytest
from src.analytics import *

def test_source_bytes_match_supplied_file():
    assert hashlib.sha256((ROOT/'data/Group_Manufacturing.csv').read_bytes()).hexdigest() == '060052a2975034c1d424fdf50089e6d94a5db736eb85f35cda0e0b907ff988af'

def test_source_integrity_and_dates():
    df, audit = load_data()
    assert audit['retained_rows'] == 100000
    assert audit['excluded_rows'] == 0
    assert str(df.Recorded_At.min()) == '2025-01-01 00:00:00'
    assert str(df.Recorded_At.max()) == '2025-03-10 10:39:00'
    assert audit['repeated_timestamps'] == 1440
    assert set(df.Recorded_At.diff().dropna().unique()) == {pd.Timedelta(0), pd.Timedelta(minutes=1)}

def test_invalid_and_duplicate_rows_excluded():
    raw = pd.read_csv(ROOT/'data/Group_Manufacturing.csv', nrows=4)
    raw.loc[1, LOSS] = -1
    raw.loc[2, 'Date'] = 'not-a-date'
    raw.loc[3, LAT] = np.inf
    data = pd.concat([raw,raw.iloc[:1]], ignore_index=True)
    df, audit = load_data(StringIO(data.to_csv(index=False)))
    assert len(df) == 1
    assert audit['invalid_rows'] == 3
    assert audit['duplicate_rows'] == 1
    assert audit['excluded_rows'] == 4

def test_schema_and_alias():
    with pytest.raises(ValueError, match='Missing required columns'):
        load_data(StringIO('Date,Machine_ID\n01-01-2025,1'))
    raw = pd.read_csv(ROOT/'data/Group_Manufacturing.csv', nrows=2).rename(columns={'Timestamp':'Time'})
    assert len(load_data(StringIO(raw.to_csv(index=False)))[0]) == 2

def test_network_quality_boundary_and_filter_invariance():
    df = pd.DataFrame({LAT:[1.,2.,3.,4.],LOSS:[1.,1.,2.,3.]})
    limits = {LAT:(2.,3.),LOSS:(1.,2.)}
    result = enrich(df, limits)
    assert result.Network_Quality.tolist() == ['High','High','Medium','Low']
    assert result.Stability_Index.between(0,100).all()
    assert enrich(df.iloc[2:],limits).Network_Quality.tolist() == result.Network_Quality.iloc[2:].tolist()

def test_effect_units_and_missing_comparisons():
    df = pd.DataFrame({LAT:[1.,2.,3.], 'High_Efficiency':[10.,20.,30.]})
    assert slope(df)['estimate'] == pytest.approx(10)
    assert np.isnan(slope(df.iloc[:1])['estimate'])
    raw,_=load_data()
    enriched=enrich(raw,reference_limits(raw))
    selected=enriched[enriched.Loss_Band=='Lower']
    assert np.isnan(kpis(selected)['packet_loss_impact_ratio'])

def test_constant_bins_and_empty_source():
    assert binned(pd.DataFrame({LAT:[1.,1.],SPEED:[2.,3.]}),LAT,SPEED).empty
    raw=pd.read_csv(ROOT/'data/Group_Manufacturing.csv', nrows=1)
    raw.loc[0,'Efficiency_Status']='Unknown'
    with pytest.raises(ValueError,match='No valid observations'):
        load_data(StringIO(raw.to_csv(index=False)))
