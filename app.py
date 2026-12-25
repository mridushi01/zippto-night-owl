import pandas as pd, streamlit as st, re
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
R=lambda n: pd.read_csv(f'results/{n}.csv')
st.title('Zippto Night Owl: keep, fix or cut?')
st.error('Verdict: fix. End free night delivery; put Gurugram and Hyderabad on a fix-or-close test.')
d=R('dashboard')
cities=st.sidebar.multiselect('City', sorted(d.city.unique()), default=sorted(d.city.unique()))
weeks=sorted(d.week.unique())
lo,hi=st.sidebar.select_slider('Weeks (week starting)', options=weeks, value=(weeks[0],weeks[-1]))
f=d[d.city.isin(cities)&d.week.between(lo,hi)]
if f.empty:
    st.warning('Select at least one city.'); st.stop()
g=f.groupby('period')[['orders','cm_before_store','store_cost']].sum()
m=(g.cm_before_store-g.store_cost)/g.orders
a,b,c=st.columns(3)
a.metric('Night margin per order', f"Rs {m['night']:.2f}")
b.metric('Day margin per order', f"Rs {m['day']:.2f}")
c.metric('Night share of orders', f"{100*g.orders['night']/g.orders.sum():.2f}%")
n=f[f.period=='night']
x=n.groupby('city')[['orders','cm_before_store','store_cost']].sum()
st.subheader('Night margin per order by city (Rs)')
st.bar_chart((x.cm_before_store-x.store_cost)/x.orders)
st.subheader('Weekly night orders')
st.line_chart(n.groupby('week').orders.sum())
st.caption('City and week filters apply to everything above. The sections below cover all cities and all 8 weeks.')
st.subheader('Free delivery experiment (per assigned user, since launch)')
st.dataframe(R('experiment_value'), hide_index=True)
st.subheader('Night result if every user paid the fee (estimate, Rs, 8 weeks)')
st.dataframe(R('scenario_fee'), hide_index=True)
st.subheader('All 12 answers and their SQL')
parts=re.split(r'^-- @(\w+)\n', open('analysis.sql').read(), flags=re.M)
for n,q in zip(parts[1::2],parts[2::2]):
    if n.startswith('q'):
        with st.expander(f'Question {int(n[1:])}'):
            st.dataframe(R(n), hide_index=True); st.code(q, language='sql')
