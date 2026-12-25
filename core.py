import json, sqlite3, numpy as np, pandas as pd
from pathlib import Path
from scipy import stats
ROOT=Path(__file__).parent

def build():
    """Load raw files into in-memory SQLite and run the cleaning SQL."""
    db=sqlite3.connect(':memory:', check_same_thread=False)
    R=ROOT/'data/raw'
    for table,f in [('raw_orders','orders_1'),('experiment','experiment_assignment'),('customers','customers'),
                    ('stores','stores'),('rider_cost','cost_rider_by_hour')]:
        pd.read_csv(R/f'{f}.csv.gz').astype({} if f!='orders_1' else {'is_test':str}).to_sql(table,db,index=False)
    db.executescript((ROOT/'sql/clean.sql').read_text())
    cost=db.execute('SELECT sum(store_cost) FROM fact').fetchone()[0]
    assert round(cost)==16*56*2300, f'night store cost wrong: {cost}'
    return db

def answers(db):
    out=[]
    for block in (ROOT/'sql/questions.sql').read_text().split('-- Q')[1:]:
        head,q=block.split('\n',1)
        num,title=head.split(' ',1)
        out.append((int(num),title,q.strip(),pd.read_sql(q,db)))
    return out

def welch(t,c):
    d=t.mean()-c.mean(); se=np.sqrt(t.var()/len(t)+c.var()/len(c))
    return dict(control=c.mean(),free=t.mean(),diff=d,low=d-1.96*se,high=d+1.96*se,
                lift_pct=100*d/abs(c.mean()),p=stats.ttest_ind(t,c,equal_var=False).pvalue)

def user_table(db):
    u=pd.read_sql("SELECT e.customer_id,e.experiment_group grp,c.city,c.signup_date FROM experiment e JOIN customers c USING(customer_id)",db).set_index('customer_id')
    f=pd.read_sql("SELECT customer_id,period,since_launch,gmv,net_revenue-rider-packaging margin FROM fact",db)
    post,pre=f[f.since_launch==1],f[f.since_launch==0]; night=post[post.period=='night']
    u['night_orders']=night.groupby('customer_id').size()
    u['day_orders']=post[post.period=='day'].groupby('customer_id').size()
    u['all_orders']=post.groupby('customer_id').size()
    u['margin']=post.groupby('customer_id').margin.sum()
    u['pre_orders']=pre.groupby('customer_id').size()
    u=u.fillna({k:0 for k in ['night_orders','day_orders','all_orders','margin','pre_orders']})
    u['converted']=(u.night_orders>0).astype(float)
    u['aov']=post.groupby('customer_id').gmv.mean()
    u['night_aov']=night.groupby('customer_id').gmv.mean()
    return u

def experiment(db):
    u=user_table(db); g=u.grp=='free_delivery'
    names={'converted':'Night conversion','night_orders':'Night orders per user','all_orders':'All orders per user',
           'day_orders':'Day orders per user','night_aov':'Night AOV (per-user mean)','aov':'AOV (per-user mean)',
           'margin':'Variable margin per user, Rs','pre_orders':'CHECK: pre-launch orders per user'}
    res=pd.DataFrame({v:welch(u[g][k].dropna(),u[~g][k].dropna()) for k,v in names.items()}).T
    days=pd.to_datetime(u.signup_date).map(pd.Timestamp.toordinal)
    n=u.grp.value_counts()
    checks={'Sample ratio p':stats.binomtest(int(n['control']),len(u),.5).pvalue,
            'City mix p':stats.chi2_contingency(pd.crosstab(u.city,u.grp)).pvalue,
            'Signup date p':stats.ttest_ind(days[g],days[~g]).pvalue,
            'Signup date gap, days (free - control)':days[g].mean()-days[~g].mean()}
    w=pd.read_sql("SELECT week,grp,count(*) n FROM fact WHERE since_launch=1 AND period='night' GROUP BY 1,2",db).pivot(index='week',columns='grp',values='n')
    w=w/n; w['lift_pct']=100*(w.free_delivery/w.control-1)
    return res,checks,w

def forecast(db,days=28):
    """Weekday mean of last 4 weeks. Returns forecast, holdout error %."""
    d=pd.read_sql("SELECT date(ist) d,city,count(*) n FROM fact WHERE since_launch=1 AND period='night' GROUP BY 1,2",db)
    s=d.pivot(index='d',columns='city',values='n').fillna(0); s.index=pd.to_datetime(s.index)
    def fit(h,n):
        m=h.tail(28).groupby(h.tail(28).index.dayofweek).mean()
        ix=pd.date_range(h.index[-1]+pd.Timedelta(days=1),periods=n)
        return pd.DataFrame(m.loc[ix.dayofweek].values,index=ix,columns=h.columns)
    test=s.tail(14); pred=fit(s.iloc[:-14],14)
    err=100*np.abs(test.values-pred.values).sum()/test.values.sum()
    return fit(s,days).round(0),err

def halo(db):
    """Bonus: day orders per customer, 8 weeks before vs after launch, night users vs the rest."""
    t=pd.read_sql("""SELECT c.customer_id,
      sum(f.period='day' AND f.since_launch=0) before, sum(f.period='day' AND f.since_launch=1) after,
      max(f.period='night' AND f.since_launch=1) night
      FROM customers c LEFT JOIN fact f USING(customer_id) GROUP BY 1""",db).fillna(0)
    g=t.groupby(t.night.map({1:'Night users',0:'Other users'}))[['before','after']].mean()
    g['change']=g.after-g.before
    ch=t.after-t.before
    w=welch(ch[t.night==1],ch[t.night==0])
    return g.round(3),w
