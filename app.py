from io import BytesIO
from datetime import time
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from src.analytics import (ROOT, LAT, LOSS, SPEED, ERROR, DEFECT, CLASSES,
                           load_data, reference_limits, enrich, kpis, summary, binned)

st.set_page_config(page_title='Factory Signal · 6G Observatory', page_icon='◈', layout='wide')
COLORS = {'High':'#53E0BD','Medium':'#F4C56A','Low':'#EC8296'}

@st.cache_data(show_spinner=False, max_entries=4)
def get_data(payload=None):
    raw, audit = load_data(BytesIO(payload)) if payload is not None else load_data()
    limits = reference_limits(raw)
    return enrich(raw, limits), audit, limits

def plot(fig):
    fig.update_layout(template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      font=dict(color='#BCCBDE',family='Arial'), margin=dict(l=16,r=16,t=40,b=25), height=340,
                      colorway=['#53E0BD','#7BAEFF','#F4C56A','#EC8296'], legend_title_text='')
    fig.update_xaxes(gridcolor='#213044')
    fig.update_yaxes(gridcolor='#213044')
    st.plotly_chart(fig, width='stretch', config={'displaylogo':False}, alt=fig.layout.title.text or f'{fig.layout.yaxis.title.text or "Network quality shares"} by {fig.layout.xaxis.title.text or "selected observations"}')

def value(x, digits=3, suffix=''):
    return f'{x:,.{digits}f}{suffix}' if pd.notna(x) and np.isfinite(x) else 'N/A'

def diagnostic(data, x, y, title):
    points = binned(data,x,y)
    st.markdown(f'#### {title}')
    if points.empty:
        st.info('Select a wider range to compare measurements.')
        return
    fig = px.line(points,x='x',y='mean',error_y='ci95',markers=True,
                  labels={'x':x,'mean':y,'n':'Observations'},hover_data=['n'])
    plot(fig)

with st.sidebar:
    st.markdown('### ◈ Factory Signal')
    st.caption('SMART MANUFACTURING / 6G RESEARCH')
    st.divider()
    st.markdown('#### Explore your factory')
    uploaded = st.file_uploader('Optional CSV snapshot',type=['csv'],help='Uses the same schema as the bundled dataset. Dates: DD-MM-YYYY.')
try:
    full,audit,limits = get_data(uploaded.getvalue() if uploaded else None)
except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as exc:
    st.error(f'Unable to analyze this CSV: {exc}')
    st.stop()
with st.sidebar:
    mode = st.selectbox('Operation mode',['All modes',*sorted(full.Operation_Mode.unique())])
    quality = st.multiselect('Network quality',CLASSES,default=CLASSES)
    classes = st.multiselect('Efficiency class',CLASSES,default=CLASSES)
    machines = st.multiselect('Machines',sorted(full.Machine_ID.unique()),placeholder='All machines')
    dates = st.date_input('Date window',value=(full.Recorded_At.min().date(),full.Recorded_At.max().date()),
                          min_value=full.Recorded_At.min().date(),max_value=full.Recorded_At.max().date())
    st.caption('Date window includes both selected days.')
    with st.expander('Time of day'):
        start_time = st.time_input('From',value=time(0,0))
        end_time = st.time_input('Through',value=time(23,59))
    st.divider()
    st.caption('UNOFFICIAL DATASET')
    st.caption('Historical snapshots • No telemetry feed connected')
    st.link_button('View project ↗','https://github.com/apk3206/Impact-of-6G-Network-Performance-on-Manufacturing-Efficiency-in-Smart-Factories',width='stretch')

df=full[full.Network_Quality.isin(quality)&full.Efficiency_Status.isin(classes)].copy()
if mode != 'All modes':
    df=df[df.Operation_Mode==mode]
if machines:
    df=df[df.Machine_ID.isin(machines)]
if len(dates)!=2:
    st.info('Select both a start and an end date.')
    st.stop()
df=df[(df.Recorded_At.dt.date>=dates[0])&(df.Recorded_At.dt.date<=dates[1])]
clock=df.Recorded_At.dt.time
df=df[(clock>=start_time)&(clock<=end_time)] if start_time<=end_time else df[(clock>=start_time)|(clock<=end_time)]
st.caption('CONNECTED INDUSTRY / EVIDENCE OBSERVATORY')
st.title('Every millisecond.\nEvery manufacturing decision.')
st.markdown('Explore the relationship between network performance, production efficiency and quality — from the factory floor to the bigger picture.')
st.markdown(':green-badge[6G research context] :blue-badge[Interactive analytics] :orange-badge[Unofficial data]')
st.space('small')
st.caption(f'{len(df):,} OF {len(full):,} OBSERVATIONS  ·  {df.Machine_ID.nunique()} MACHINES  ·  {dates[0]:%d %b %Y} — {dates[1]:%d %b %Y}')
if df.empty:
    st.warning('No observations match these filters. Widen the date window or select more classes and network bands.')
    st.stop()
if set(classes)!=set(CLASSES):
    st.warning('Efficiency filtering conditions on the outcome. Restore all classes for population-level comparisons.')
if len(df)<100:
    st.info('Small selection: estimates may be unstable. Inspect sample counts before interpreting differences.')
cols=st.columns(4)
for col,label,metric in zip(cols,['Median latency','Mean packet loss','Mean production speed','High efficiency share'],
                            [value(df[LAT].median(),2,' ms'),value(df[LOSS].mean(),2,'%'),value(df[SPEED].mean(),1,' u/hr'),value(df.High_Efficiency.mean(),2,'%')]):
    col.metric(label,metric,border=True)
st.write('')
overview,efficiency,quality_tab,modes,insights=st.tabs(['Network overview','Efficiency & output','Quality & errors','Operation modes','Insights & research'])

with overview:
    left,right=st.columns([1.65,1])
    with left:
        st.markdown('#### Network pulse')
        resolution=st.segmented_control('Trend resolution',['Hourly','Daily'],default='Daily', required=True)
        trend=df.set_index('Recorded_At').resample('h' if resolution=='Hourly' else 'D').agg({LAT:'mean',LOSS:'mean','Stability_Index':'mean'})
        plot(px.line(trend,x=trend.index,y=LAT,labels={'Recorded_At':'Recorded time',LAT:'Mean latency (ms)'}))
        st.caption('Aggregated across the selected machines; gaps mean no observations.')
    with right:
        st.markdown('#### Network quality mix')
        counts=df.Network_Quality.value_counts().rename_axis('Quality').reset_index(name='Observations')
        plot(px.pie(counts,names='Quality',values='Observations',hole=.73,color='Quality',color_discrete_map=COLORS))
        st.caption('Relative bands use the worse of latency and loss tiers.')
    c1,c2=st.columns(2)
    with c1:
        st.markdown('#### Latency distribution')
        plot(px.histogram(df,x=LAT,nbins=45,color_discrete_sequence=['#7BAEFF']))
    with c2:
        st.markdown('#### Packet loss over time')
        plot(px.line(trend,x=trend.index,y=LOSS,labels={LOSS:'Mean packet loss (%)'}))
    with st.expander('Loss distribution and daily variability'):
        plot(px.histogram(df,x=LOSS,nbins=40))
        daily=df.set_index('Recorded_At').resample('D').agg(latency_sd_ms=(LAT,'std'),loss_sd_pct=(LOSS,'std'),observations=(LAT,'size'))
        st.dataframe(daily,width='stretch',alt='Daily network variability and observation counts')
        st.caption('Cross-observation variability mixes machine differences; it is not packet-level jitter.')

with efficiency:
    c1,c2=st.columns(2)
    with c1:
        st.markdown('#### Efficiency by network quality')
        counts=pd.crosstab(df.Network_Quality,df.Efficiency_Status).reindex(index=CLASSES,columns=CLASSES,fill_value=0)
        pct=counts.div(counts.sum(axis=1).replace(0,np.nan),axis=0).mul(100).reset_index().melt(id_vars='Network_Quality',var_name='Efficiency',value_name='Share (%)')
        plot(px.bar(pct,x='Network_Quality',y='Share (%)',color='Efficiency',color_discrete_map=COLORS,category_orders={'Network_Quality':CLASSES,'Efficiency':CLASSES}))
    with c2:
        diagnostic(df,LAT,'High_Efficiency','High-efficiency share vs latency')
    c1,c2=st.columns(2)
    with c1:
        diagnostic(df,LAT,SPEED,'Throughput response')
    with c2:
        st.markdown('#### Individual production observations')
        sample=df.sample(min(len(df),2500),random_state=42)
        plot(px.scatter(sample,x=LAT,y=SPEED,color='Efficiency_Status',color_discrete_map=COLORS,opacity=.45,hover_data=['Machine_ID','Operation_Mode']))
        st.caption(f'Deterministic sample of {len(sample):,} rows for readability. Summaries use every selected row.')
    st.caption('Binned means use 10 equal-width bins. Error bars: descriptive 95% intervals assuming independent rows; no causal interpretation.')
    st.dataframe(summary(df,'Latency_Band'),hide_index=True,width='stretch',alt='Production and quality outcomes by latency band')

with quality_tab:
    c1,c2=st.columns(2)
    with c1:
        diagnostic(df,LOSS,ERROR,'Operational errors vs packet loss')
    with c2:
        diagnostic(df,LOSS,DEFECT,'Defects vs packet loss')
    st.caption('Error bars: descriptive 95% intervals assuming independent observations.')
    st.markdown('#### Quality under combined network conditions')
    grid=df.pivot_table(index='Latency_Band',columns='Loss_Band',values=DEFECT,aggfunc='mean',observed=True)
    plot(px.imshow(grid,text_auto='.2f',color_continuous_scale='Teal',labels={'color':'Mean defect %'}))
    st.dataframe(summary(df,'Loss_Band'),hide_index=True,width='stretch',alt='Production and quality outcomes by packet loss band')

with modes:
    st.markdown('#### Does operating context change the picture?')
    mode_summary=summary(df,['Operation_Mode','Network_Quality'])
    plot(px.bar(mode_summary,x='Operation_Mode',y='speed_units_hr',color='Network_Quality',barmode='group',color_discrete_map=COLORS,hover_data=['observations'],labels={'speed_units_hr':'Mean speed (units/hour)'}))
    st.dataframe(mode_summary,hide_index=True,width='stretch',alt='Production outcomes by operating mode and network quality')
    st.info('These comparisons describe observed groups. The research paper adjusts for recorded mechanical conditions and machine identity; neither comparison establishes causality.')

with insights:
    st.markdown('#### Measurement before investment')
    st.info('No validated engineering threshold is established by this dataset. Treat the bands below as exploration guides, then validate process-specific limits with controlled factory measurements.')
    st.write('')
    metrics=kpis(df)
    c=st.columns(4)
    labels=['Stability proxy / 100','Latency sensitivity · pp/ms','Loss impact · speed ratio','Network–efficiency · ρ']
    for col,label,metric in zip(c,labels,metrics.values()):
        col.metric(label,value(metric,4),border=True)
    st.markdown('#### Reference bands')
    st.dataframe(pd.DataFrame([{'Metric':name,'Lower-third boundary':limits[key][0],'Upper-third boundary':limits[key][1]} for name,key in [('Latency (ms)',LAT),('Packet loss (%)',LOSS)]]),hide_index=True,width='stretch',alt='Relative latency and loss tercile boundaries')
    st.caption('Boundaries derive from the complete loaded source and remain fixed across filters. They are not SLAs or verified risk zones.')
    with st.expander('KPI definitions & interpretation'):
        st.markdown('''- **Stability proxy:** 100 × [1 − average of latency/q67 and loss/q67, each clipped to [0,1]]. A custom health proxy; it does not measure temporal stability.
- **Latency sensitivity:** slope of the High-efficiency indicator (0/100) versus latency; percentage points per millisecond.
- **Loss impact ratio:** upper-loss-tercile mean speed divided by lower-loss-tercile mean speed. One means equal observed means. N/A means a comparison group is missing.
- **Network–efficiency correlation:** Spearman correlation of the stability proxy with Low=0, Medium=1, High=2. A correlation does not identify a breakpoint.

Filtering on efficiency can bias these associations. No causal effect or validated tolerance is inferred.''')
    st.markdown('#### Research library')
    st.caption('Bundled reports describe the original 100,000-row dataset, independent of current filters or uploads.')
    links=st.columns(3)
    for col,name,label in zip(links,['research_paper.md','executive_summary.md','figures.html'],['Research paper ↓','Executive brief ↓','Interactive figures ↓']):
        path=ROOT/'reports'/name
        if path.exists():
            col.download_button(label,path.read_bytes(),file_name=name,mime='text/html' if name.endswith('html') else 'text/markdown',width='stretch')
    with st.expander('Data validation audit'):
        st.json(audit)
        st.caption('Timestamp parsing: DD-MM-YYYY HH:MM:SS. Invalid records and exact duplicates are excluded, without imputation.')

st.divider()
left,right=st.columns([3,1])
left.caption('FACTORY SIGNAL  /  Built by Ansh Patel  ·  Exploratory associations, transparent methods.')
right.download_button('Export filtered observations ↓',df.to_csv(index=False).encode(),file_name='factory_signal_filtered.csv',mime='text/csv',width='stretch')
