import streamlit as st
import pandas as pd
from market import MARKETS,SOURCES,benchmark,NCR_SUB
from model import Inputs,run,CR
from justification import price_sources,breakdown
from reports import excel_report,ppt_report
st.set_page_config(page_title='Office occupancy strategy',layout='wide')
st.title('Office occupancy strategy')
st.caption('ANAROCK | Purchase vs traditional lease vs managed workspace')
with st.sidebar:
    client=st.text_input('Client','ABC'); city=st.selectbox('Market',list(MARKETS))
    seats=st.number_input('Seats',1,100000,1000); area=st.number_input('Sq ft per seat',20.,300.,65.); years=st.slider('Occupancy years',1,20,5)
    budget=st.number_input('Initial budget (₹ Cr; 0 = unspecified)',0.,10000.,0.)
r,p,m=benchmark(city,area)
st.subheader('Property pricing')
a,b,c=st.columns(3)
purchase=a.number_input('Purchase ₹/sq ft',0.,value=float(p),key=f'p{city}')
rent=b.number_input('Rent ₹/sq ft/month',0.,value=float(r),key=f'r{city}')
managed=c.number_input('Managed ₹/seat/month',0.,value=float(m),key=f'm{city}{area}')
st.caption('Market averages and derived estimates, not property quotations. Area is a client planning assumption.')
if city in NCR_SUB: st.warning('Purchase and managed pricing use Delhi-NCR regional proxies.')
st.subheader('Additional quoted costs (optional)')
st.caption('No verified client-specific values are available. Zero means excluded, not free. Enter only documented terms.')
a,b,c=st.columns(3)
acq=a.number_input('Acquisition charges (%)',0.,100.,0.)/100
fit=b.number_input('Fit-out ₹/sq ft (buy and lease)',0.,value=0.)
esc=c.number_input('Annual contract escalation (%)',0.,100.,0.)/100
a,b=st.columns(2)
ld=a.number_input('Lease deposit (months)',0.,60.,0.); md=b.number_input('Managed deposit (months)',0.,60.,0.)
x=Inputs(seats,area,years,purchase,rent,managed,acq,fit,ld,md,esc)
rows=run(x)
st.subheader('Financial comparison')
for col,row in zip(st.columns(3),rows):
    col.metric(row['option'],f'₹{row["total"]/CR:,.2f} Cr'); col.caption(f'Initial cash: ₹{row["initial"]/CR:,.2f} Cr')
    if budget: col.caption('Within initial budget' if row['initial']/CR<=budget else 'Above initial budget')
st.caption('Total cash expenditure includes deposits paid, without assuming refunds. Purchase retains an asset. Unquoted costs and taxes are excluded; not a like-for-like total cost of occupancy.')
st.dataframe(pd.DataFrame([{'Option':v['option'],'Initial cash (₹ Cr)':v['initial']/CR,'Contract payments (₹ Cr)':v['fees']/CR,'Total expenditure (₹ Cr)':v['total']/CR} for v in rows]),hide_index=True)
st.subheader('Justification of every amount')
st.dataframe(pd.DataFrame(price_sources(x,city)),hide_index=True)
for name,url in SOURCES.items(): st.markdown(f'[{name}]({url})')
for row in rows:
    st.markdown('**'+row['option']+'**'); st.dataframe(pd.DataFrame([(n,f,v/CR) for n,f,v in breakdown(x,row)],columns=['Component','Calculation','₹ Cr']),hide_index=True)
st.download_button('Download Excel',excel_report(x,city,client,budget),'occupancy.xlsx')
st.download_button('Download PowerPoint',ppt_report(x,city,client,budget),'occupancy.pptx')
