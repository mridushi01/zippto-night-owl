import pandas as pd, streamlit as st, re
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
R=lambda n: pd.read_csv(f'results/{n}.csv')
st.title('Zippto Night Owl: keep, fix or cut?')
st.error('Verdict: fix. End free night delivery; put Gurugram and Hyderabad on a fix-or-close test.')
cm=R('q06').set_index('period').cm_per_order
a,b,c,d=st.columns(4)
a.metric('Night margin per order', f"Rs {cm['night']}")
b.metric('Day margin per order', f"Rs {cm['day']}")
c.metric('Night share of orders', f"{R('q03').iloc[0,0]}%")
d.metric('Night repeat rate', f"{R('q08').repeat_pct[0]}%")
st.subheader('Night margin per order by city (Rs)')
st.bar_chart(R('q07').set_index('city').cm_per_order)
st.subheader('Weekly night orders')
w=R('weekly'); st.line_chart(w[w.period=='night'].set_index('week').orders)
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
