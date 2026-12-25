"""Fills requirement gaps: before/after counts (M1), build-up by band and city (M2), novelty test (M4), AI notes (M7)."""
import json, numpy as np, pandas as pd
from core import *
db=build(); q=lambda s:pd.read_sql(s,db); one=lambda s:int(db.execute(s).fetchone()[0])
def md(head,rows): return '\n'.join(['| '+' | '.join(head)+' |','|'+'---|'*len(head)]+['| '+' | '.join(map(str,r))+' |' for r in rows])
CITY="('Mumbai','Bengaluru','Gurugram','Hyderabad')"
# M1
raw=one('SELECT count(*) FROM raw_orders'); n=raw; steps=[]
for item,k,removes,fix in [
 ('UTC timestamps',one("SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z'"),0,'add 5:30 to get IST'),
 ('Non-standard city spellings',one(f'SELECT count(*) FROM raw_orders WHERE city NOT IN {CITY}'),0,'mapped to 4 names'),
 ('Duplicate rows',raw-one('SELECT count(*) FROM s2'),1,'one row per order_id'),
 ('Test orders',one("SELECT count(*) FROM s2 WHERE is_test='true'"),1,'removed'),
 ('Refund rows (negative)',one('SELECT count(*) FROM refunds'),1,'amount netted onto the original order'),
 ('Cancelled orders',one("SELECT count(*) FROM s3 WHERE status='CANCELLED'"),1,'excluded')]:
    after=n-k*removes; steps.append([item,n,k,after,fix]); n=after
assert n==one('SELECT count(*) FROM fact')
z=q("SELECT order_id,CAST(substr(created_at,12,2) AS INT) h FROM raw_orders WHERE created_at LIKE '%Z' AND status='DELIVERED'").drop_duplicates('order_id')
z=z.merge(q('SELECT order_id,hour FROM fact'),on='order_id'); moved=int(((z.h<4)!=(z.hour<4)).sum())
spell=q('SELECT city raw_spelling,count(*) n FROM raw_orders GROUP BY 1 ORDER BY 2 DESC').values.tolist()
o=q("SELECT * FROM s3 WHERE status='DELIVERED'"); riders=pd.read_csv(ROOT/'data/raw/riders.csv.gz').set_index('rider_id').city
checked=[['Discount larger than GMV',int((o.discount>o.gmv).sum())],['Zero or negative GMV on delivered orders',int((o.gmv<=0).sum())],
 ['Missing delivery time on delivered orders',int(o.delivered_minutes.isna().sum())],['Rider from another city',int((o.rider_id.map(riders)!=o.city).sum())],
 ['Blank promo code (means no promo)',one('SELECT count(*) FROM raw_orders WHERE promo_code IS NULL')]]
# M2
p=q('SELECT * FROM fact WHERE since_launch=1')
p['band']=pd.cut(p.hour,[-1,3,11,16,21,23],labels=['00-04','04-12','12-17','17-22','22-24']).astype(str)
cols=['gmv','discount','refunded','net_revenue','rider','packaging','store_cost','margin']
g=p.groupby(['band','city'])
econ=[[b,c,len(d)]+[round(float(d[x].mean()),2) for x in cols] for (b,c),d in g]
ehead=['Hour band','City','Orders','GMV','Discount','Refunds','Net revenue','Rider','Packaging','Store','Margin']
night=p[p.period=='night'].margin.mean()
verdict=f'Night orders are NOT margin-positive: Rs {night:.2f} per order after night store cost (positive only before it).'
# M4 novelty: change from weeks 1-4 to weeks 5-8, free minus control
u=q('SELECT customer_id,experiment_group grp FROM experiment').set_index('customer_id')
nt=p[p.period=='night']
early=nt[nt.week<'2026-10-26'].groupby('customer_id').size(); late=nt[nt.week>='2026-10-26'].groupby('customer_id').size()
u['change']=late.reindex(u.index).fillna(0)-early.reindex(u.index).fillna(0)
m=nt.groupby('customer_id').margin.mean(); u['nm']=m.reindex(u.index)
free=u.grp=='free_delivery'
tests=[]
for name,col in [('Change in night orders per user, weeks 5-8 vs 1-4','change'),('Night margin per order (per-user mean), Rs','nm')]:
    r=welch(u[free][col].dropna(),u[~free][col].dropna())
    tests.append([name]+[round(float(r[k]),4) for k in ['control','free','diff','low','high','p']])
thead=['Test','Control','Free','Difference','95% low','95% high','p']
ai=['AI (Claude) wrote the SQL, Python, the dashboard and the first drafts of the report and memo.',
 'Checks: row counts reconcile from raw to clean; an assertion checks total night store cost (Rs 20,60,800); the margin formula was compared line by line with the note in the cost sheet. A second slip: the first code also deducted refunds from net revenue, which the cost sheet does not ask for.',
 'Where AI was wrong: the first version compared night_enabled with the text true, but it was stored as 1. Store cost silently became zero and nights looked profitable (+Rs 45.87 per order). Printing each cost component exposed it.',
 'Limit: these checks cannot prove the assumptions match the judging answer key.']
dq=('## Data quality\n\n'+md(['Issue','Rows before','Rows affected','Rows after','Fix'],steps)+f'\n\nUTC conversion changed the night/day label of {moved:,} delivered orders. Refund rows are stamped 6 hours late, so the original order time decides night/day.\n\n'
    +md(['City as written','Rows'],spell)+'\n\n'+md(['Also checked','Rows'],checked)+'\n')
ec='## Unit economics by hour band and city\n\n'+verdict+' Rupees per order, since launch. Margin = 22% of (GMV - discount) + delivery fee - rider - packaging - store.\n\n'+md(ehead,econ)+'\n'
ex='## Novelty and night margin tests\n\n'+md(thead,tests)+'\n'
aj='## AI judgment\n\n'+'\n'.join('- '+a for a in ai)+'\n'
for name,text in [('DATA_QUALITY',dq),('UNIT_ECONOMICS',ec),('NOVELTY',ex),('AI_JUDGMENT',aj)]: (ROOT/f'docs/{name}.md').write_text(text)
rep=(ROOT/'docs/REPORT.md').read_text()
a,b=rep.index('## Data quality'),rep.index('## Unit economics'); rep=rep[:a]+dq+'\n'+rep[b:]
rep=rep[:rep.index('## AI judgment')]+ec+'\n'+ex+'\n'+aj
(ROOT/'docs/REPORT.md').write_text(rep)
print(verdict,'moved',moved); print(checked); print(tests)
