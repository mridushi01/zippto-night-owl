import pandas as pd, re
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
s=getSampleStyleSheet()
R=lambda n: pd.read_csv(f'results/{n}.csv')
P=lambda t,st='BodyText': Paragraph(t,s[st])
def T(rows,w=None):
    t=Table([[P(str(c)) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP')]))
    return t
f=lambda n:R(n)
def kv(n): d=f(n); return dict(zip(d.iloc[:,0],d.iloc[:,1]))
gmv='; '.join(f'{i+1}. {r.city} {r.net_gmv:,.2f}' for i,r in f('q02').iterrows())
a,o,cm,rr=kv('q04'),kv('q05'),kv('q06'),kv('q09'); e=f('q12').set_index('g'); r8=f('q08').iloc[0]; c7=f('q07').iloc[0]
ans=[['Delivered orders, 16 weeks',f"{f('q01').iloc[0,0]:,}"],['Net GMV by city since launch (Rs)',gmv],
['Night share of orders',f"{f('q03').iloc[0,0]}%"],['AOV night / day (Rs)',f"{a['night']} / {a['day']}"],
['On-time night / day',f"{o['night']}% / {o['day']}%"],['Contribution margin per order night / day (Rs)',f"{cm['night']} / {cm['day']}"],
['Worst city, night margin per order',f"{c7.city} (Rs {c7.cm_per_order})"],['Night repeat rate',f"{r8.repeat_pct}% of {int(r8.night_customers):,}"],
['Refund rate night / day',f"{rr['night']}% / {rr['day']}%"],['Duplicate rows removed',f"{f('q10').iloc[0,0]:,}"],['Raw rows in UTC',f"{f('q11').iloc[0,0]:,}"],
['Night orders per user: free / control; lift',f"{e.per_user['free_delivery']:.4f} / {e.per_user['control']:.4f}; +{e.lift_pct['free_delivery']}%"]]
story=[P('Memo to the CFO','Title'),P('<b>Subject:</b> Night delivery: fix it, do not keep it as it is'),
P('<b>Recommendation.</b> End the night fee waiver now. Keep nights running in Bengaluru and Mumbai. Put Gurugram and Hyderabad on a 4-week fix-or-close test.','Heading3'),
P('<b>What it costs today.</b> Over the 8 weeks since launch, night orders lost about Rs 6.32 lakh after rider, packaging and night store cost. A night order loses Rs 21.52; a day order earns Rs 97.17. You are right that nights burn cash today.'),
P('<b>Why.</b> Each night order earns Rs 48.71 before store cost, but stores average about 33 orders a night and need about 47 to break even.'),
P('<b>The habit argument.</b> 85.72% of night customers ordered at night at least twice. Free delivery raised night orders per user by 14.85% but lowered contribution per assigned user from Rs 371.84 to Rs 364.37. Weekly night orders have also drifted down.'),
P('<b>Expected effect.</b> We estimate that charging the fee cuts the 8-week night loss from about Rs 6.32 lakh to Rs 3.68 lakh. In that estimate Bengaluru earns Rs 75,430, Mumbai is near break-even (minus Rs 6,086), and Gurugram and Hyderabad still lose Rs 4.37 lakh together.'),
P('<b>Decision rule for the test.</b> Run fewer night stores in Gurugram and Hyderabad for 4 weeks. Close nights in a city if its weekly night result, after store cost, is still negative in weeks 3 and 4.'),
P('<b>What we do not know.</b> The experiment tested the fee, not night delivery itself, so some night orders may have been day orders anyway. Fewer stores could lengthen delivery times and lose orders. The estimate assumes all users behave like the control group.'),
PageBreak(),P('Zippto Night Owl: keep, fix or cut?','Title'),P('Decision','Heading2'),
P('<b>Do not keep nights as they run today. End free night delivery, keep and tune Bengaluru and Mumbai, and put Gurugram and Hyderabad on a time-boxed fix-or-close test.</b>'),
P('Over 8 weeks (56 nights) night orders lost about Rs 6.32 lakh after rider, packaging and night store cost. Day orders earn Rs 97.17 each; night orders lose Rs 21.52 each.'),
P('Why','Heading2'),
P('1. <b>The CFO is right about today.</b> Before store cost a night order earns Rs 48.71, but the Rs 20.6 lakh night store cost more than wipes that out. At that margin a store needs about 47 orders a night to break even; it averages about 33.'),
P('2. <b>Free delivery costs more than it brings.</b> It lifted night orders per user by 14.85%, but contribution per assigned user (day and night, before store cost) fell from Rs 371.84 to Rs 364.37.'),
P('3. <b>Growth has only part of a case.</b> 85.72% of night customers ordered at night at least twice, but weekly night orders fell from 3,946 in the first week to 3,538 in the eighth. Repeat use alone does not show added profit.'),
P('4. <b>The problem differs by city.</b> Estimate if every user paid the fee and behaved like the control group (8 weeks, Rs):'),
T([['City','Actual night result','Estimated with fee']]+[[r.city,f'{r.actual_night_profit:,.0f}',f'{r.est_night_profit:,.0f}'] for r in f('scenario_fee').itertuples()]),
P('Ending free delivery alone still leaves nights about Rs 3.7 lakh negative; almost all of the remaining loss is in Gurugram and Hyderabad.'),
P('5. Night service is better on time (80.31% against 66.58%) but refunds are higher (2.72% against 1.81%).'),
P('Next steps','Heading2'),
P('Remove the night fee waiver now. In Gurugram and Hyderabad, test fewer night stores for 4 weeks and close nights there if the city is still loss-making. Track contribution per store-night weekly, and investigate night refunds.'),
P('Limits','Heading2'),
P('The experiment tests the delivery fee, not whether night delivery itself creates new demand, so it cannot show how many night orders would otherwise have been day orders. The fee scenario is an estimate. Fewer stores may lengthen delivery times and lose orders. Results cover only 8 weeks.'),
PageBreak(),P('The 12 answers','Heading2'),T([['#','Question','Answer']]+[[i+1,*x] for i,x in enumerate(ans)],[25,190,260]),
P('Cleaning and assumptions','Heading2'),
P('legacy_pos timestamps converted from UTC to IST (+5:30). Test orders removed. One row kept per order_id. City spellings mapped to 4 cities. Only DELIVERED orders counted. Refunds (id suffix -R) are linked to their original order and take its day/night period.'),
P('Net revenue follows cost_sheet.json, so refunds are not subtracted from margin. Store cost = 16 night stores x 56 nights x Rs 2,300.'),
T([['Margin per order (Rs)','Night','Day'],['Main definition','-21.52','97.17'],['Less 22% of refunds','-24.36','94.88'],['Less full refunds','-34.44','86.76']]),
P('SQL for every answer is in analysis.sql, blocks q01 to q12.')]
SimpleDocTemplate('report.pdf').build(story)
