from core import *
from reportlab.platypus import SimpleDocTemplate,Paragraph
from reportlab.lib.styles import getSampleStyleSheet
db=build(); q=lambda s:pd.read_sql(s,db)
def md(d):
    d=d.reset_index() if d.index.name or d.index.dtype!='int64' else d
    return '\n'.join(['| '+' | '.join(map(str,d.columns))+' |','|'+'---|'*len(d.columns)]+['| '+' | '.join(map(str,r))+' |' for r in d.values.tolist()])
post=q('SELECT * FROM fact WHERE since_launch=1'); night=post[post.period=='night']
exp,checks,weekly=experiment(db); fc,err=forecast(db)
city=night.groupby('city').margin.agg(['mean','sum']).round(2)
ctl=night[night.grp=='control']; before=(ctl.margin+ctl.store_cost).mean()
need=2300/before; have=len(night)/896; lo=weekly.lift_pct
memo=f"""# CFO memo: night delivery
**Decision:** Nights lose money today. End the free-delivery waiver now. Stop or shrink night service in Hyderabad and Gurugram unless a 4-week trial with fewer night stores closes the gap. Keep Bengaluru and Mumbai on trial with the fee.

**Evidence**

1. Night contribution is Rs {night.margin.mean():.2f} per order (day Rs {post[post.period=='day'].margin.mean():.2f}), a total of Rs {night.margin.sum():,.0f} over 56 nights. By city: {', '.join(f'{c} {v:.2f}' for c,v in city['mean'].items())}.
2. With the fee charged, an order earns Rs {before:.2f} before store cost, so a store needs about {need:.0f} orders a night to break even. The current average is {have:.1f}.
3. Free delivery raised night orders {exp.loc['Night orders per user','lift_pct']:.1f}% but lowered variable margin per user by Rs {-exp.loc['Variable margin per user, Rs','diff']:.2f} (95% CI {-exp.loc['Variable margin per user, Rs','high']:.2f} to {-exp.loc['Variable margin per user, Rs','low']:.2f}). Weekly lift fell from {lo.iloc[0]:.0f}% to {abs(lo.iloc[-1]):.0f}%, and day orders did not measurably change.

**Risks:** Store cost is the deciding assumption: without it nights are positive. Fewer stores may mean slower delivery and lost orders. 8 weeks is short for judging habit. The test measures free delivery, not the effect of offering night service at all. Signup dates differ slightly between groups.
"""
(ROOT/'docs/CFO_MEMO.md').write_text(memo)
st=getSampleStyleSheet()
SimpleDocTemplate(str(ROOT/'docs/CFO_MEMO.pdf')).build([Paragraph(re_,st['Heading2' if i==0 else 'BodyText']) for i,re_ in
  enumerate(l.replace('# ','').replace('**Decision:**','<b>Decision:</b>').replace('**Evidence**','<b>Evidence</b>').replace('**Risks:**','<b>Risks:</b>') for l in memo.split('\n') if l)])
one=lambda s:db.execute(s).fetchone()[0]
steps=[('Raw rows',one('SELECT count(*) FROM raw_orders'),'-'),
('UTC timestamps (raw rows)',one("SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z'"),'+5:30 before assigning night/day'),
('Non-standard city spelling (raw rows)',one("SELECT count(*) FROM raw_orders WHERE city NOT IN ('Mumbai','Bengaluru','Gurugram','Hyderabad')"),'mapped to 4 names'),
('Duplicate rows',one('SELECT count(*)-count(DISTINCT order_id) FROM raw_orders'),'one per order_id'),
('Test orders (after dedup)',one("SELECT count(*) FROM s2 WHERE is_test='true'"),'removed'),
('Refund rows (negative)',one('SELECT count(*) FROM refunds'),'netted onto original order'),
('Cancelled',one("SELECT count(*) FROM s3 WHERE status='CANCELLED'"),'excluded'),
('Clean delivered orders',one('SELECT count(*) FROM fact'),'final')]
dq='## Data quality\n\n'+md(pd.DataFrame(steps,columns=['Item','Rows','Fix']))+'\n\nRefund rows are stamped 6 hours after the order, so they must not decide night/day.\n'
(ROOT/'docs/DATA_QUALITY.md').write_text(dq)
a=''.join(f'\n### Q{n}. {t}\n\n{md(d)}\n\n```sql\n{s}\n```\n' for n,t,s,d in answers(db))
band=post.assign(band=pd.cut(post.hour,[-1,3,11,16,21,23],labels=['00-04','04-12','12-17','17-22','22-24']).astype(str)).pivot_table(index='band',columns='city',values='margin').round(2)
rep=f"""# Zippto Night Owl report

{memo}
{dq}
## Unit economics
Margin = 22% x (GMV - discount) + delivery fee - rider - Rs 7 packaging - night store cost.
Store cost = 16 stores x 56 nights x Rs 2,300 = Rs 20,60,800, spread over night orders by city and week.
Per the cost sheet, refunds are not deducted from margin. Also deducting the 22% on refunded GMV gives Rs {night.margin.mean()-.22*night.refunded.mean():.2f} per night order. The sign does not change.

{md(band)}

## 12 questions
{a}
## Experiment
{md(exp.astype(float).round(4))}

Checks: {', '.join(f'{k} = {v:.3f}' for k,v in checks.items())}. Pre-launch ordering is balanced; the small signup-date gap is a caveat.

{md(weekly.round(3))}

AOV is a per-user mean among users who ordered, so it compares self-selected buyers. Variable margin excludes fixed store cost.

## Bonus
Forecast: {fc.values.sum():,.0f} night orders in 28 days (14-day holdout error {err:.1f}%). Day orders: see the experiment table.

## AI judgment
AI (Claude) wrote the SQL, app and first draft of this report.
- Where it was wrong: the first version matched night_enabled against the text 'true', but it is stored as 1. Store cost silently became zero and nights looked profitable (+45.87). Printing each cost component exposed it; an assertion now checks the Rs 20,60,800 total.
- A second slip: an early check counted refund rows as orders, which seemed to show night orders before launch.
- Checks used: row counts reconcile from raw to clean; duplicate copies agree on time after UTC conversion; refunds all match an original order.
"""
(ROOT/'docs/REPORT.md').write_text(rep); (ROOT/'docs/ANSWERS.md').write_text(a)
print(memo)
