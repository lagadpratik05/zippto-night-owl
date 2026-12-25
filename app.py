import re, pandas as pd, streamlit as st
from core import *
st.set_page_config(page_title='Zippto Night Owl',page_icon='🦉',layout='wide')

@st.cache_resource(show_spinner='Cleaning 340k rows...')
def load():
    db=build(); f=pd.read_sql('SELECT * FROM fact',db)
    f['hour_band']=pd.cut(f.hour,[-1,3,11,16,21,23],labels=['00-04 night','04-12','12-17','17-22','22-24']).astype(str)
    a=answers(db); e=experiment(db); fc=forecast(db); h=halo(db); db.execute('PRAGMA query_only=ON')
    return db,f,a,e,fc,h
db,f,ans,(exp,checks,weekly),(fc,err),(hg,hw)=load()

st.markdown("""<style>
.hero{background:linear-gradient(120deg,#1f2b57,#3b2a6b);border-radius:18px;padding:22px;margin-bottom:12px}
.hero h1{margin:0;padding:0;font-size:1.9rem}.hero p{margin:6px 0 0;color:#FFC800}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:8px 0 16px}
.card{background:#18213D;border:1px solid #2c3963;border-radius:14px;padding:14px}
.card small{color:#9aa6c8}.card b{display:block;font-size:1.5rem}
</style>""",unsafe_allow_html=True)

def cards(items):
    st.markdown('<div class="grid">'+''.join(f'<div class="card"><small>{k}</small><b>{v}</b></div>' for k,v in items)+'</div>',unsafe_allow_html=True)

def kpis(d):
    r=d.groupby('customer_id').size()
    cards([('Orders',f'{len(d):,}'),('GMV',f'₹{d.gmv.sum()/1e5:,.1f} L'),('AOV',f'₹{d.gmv.mean():.0f}'),
        ('Margin / order',f'₹{d.margin.mean():.1f}'),('Repeat rate',f'{100*(r>=2).mean():.1f}%'),('On-time',f'{100*d.on_time.mean():.1f}%')])

def summary(d,by):
    return d.groupby(by).agg(orders=('order_id','size'),gmv=('gmv','sum'),aov=('gmv','mean'),
        margin_per_order=('margin','mean'),total_margin=('margin','sum'),on_time=('on_time','mean')).round(2)

st.markdown('<div class="hero"><h1>🦉 Zippto Night Owl</h1><p>Are late-night orders making or losing money?</p></div>',unsafe_allow_html=True)
tabs=st.tabs(['🎯 Decision','📊 Dashboard','💰 Economics','🧪 Experiment','❓ 12 answers','🧹 Data quality','🌙 Bonus','💬 Ask','🤖 AI use'])
post=f[f.since_launch==1]; night=post[post.period=='night']; day=post[post.period=='day']
with tabs[0]:
    cards([('Night margin / order',f'🔴 ₹{night.margin.mean():.2f}'),('Day margin / order',f'🟢 ₹{day.margin.mean():.2f}'),
        ('8-week night result',f'₹{night.margin.sum()/1e5:.2f} L'),('Night share of orders',f'{100*len(night)/len(post):.1f}%')])
    st.bar_chart(night.groupby('city').margin.mean().round(2),color='#FF6B6B',y_label='Night margin per order ₹')
    st.markdown((ROOT/'docs/CFO_MEMO.md').read_text())
with tabs[1]:
    st.caption('Empty filter = all. Night store cost is spread over night orders by city and week.')
    d=f
    for col,(label,key) in zip(st.columns(4),[('City','city'),('Hour band','hour_band'),('Week','week'),('Experiment group','grp')]):
        pick=col.multiselect(label,sorted(f[key].dropna().unique()))
        if pick: d=d[d[key].isin(pick)]
    if d.empty: st.warning('No orders match.')
    else:
        kpis(d)
        w=summary(d,'week')
        w['repeat_pct']=d.groupby(['week','customer_id']).size().ge(2).groupby('week').mean()*100
        for i,m in enumerate(['orders','gmv','aov','margin_per_order','on_time','repeat_pct']):
            if i%2==0: cols=st.columns(2)
            cols[i%2].markdown(f"**{m.replace('_',' ').title()} by week**"); cols[i%2].line_chart(w[m],height=220,color='#FFC800')
        st.subheader('Drill down: city → store → orders')
        city=st.selectbox('City',sorted(d.city.unique())); c=d[d.city==city]
        st.dataframe(summary(c,'store_id'))
        store=st.selectbox('Store',sorted(c.store_id.unique())); o=c[c.store_id==store]
        st.dataframe(o[['order_id','ist','hour','gmv','discount','delivery_fee','refunded','rider','store_cost','margin']].head(500))
        st.download_button('Download selection (CSV)',summary(d,['city','week','hour_band']).to_csv(),'selection.csv')
with tabs[2]:
    st.markdown((ROOT/'docs/UNIT_ECONOMICS.md').read_text())
    st.subheader('Build-up per order since launch (₹)')
    st.dataframe(post.groupby('period')[['gmv','discount','refunded','net_revenue','rider','packaging','store_cost','margin']].mean().round(2).T)
    st.subheader('Margin per order: hour band × city')
    st.dataframe(post.pivot_table(index='hour_band',columns='city',values='margin').round(2))
    st.subheader('Sensitivity: night margin per order')
    base=night.margin.mean(); adj=0.22*night.refunded.mean()
    st.table(pd.DataFrame({'₹ per order':[base,base-adj,base+night.store_cost.mean()]},
        index=['Base (cost sheet formula)','Also remove 22% on refunds','Exclude night store cost']).round(2))
    cost=st.slider('What if: store cost per night (₹)',0,3000,2300,100)
    st.metric('Night margin per order ₹',f'{base+night.store_cost.mean()*(1-cost/2300):.2f}')
with tabs[3]:
    st.markdown((ROOT/'docs/NOVELTY.md').read_text())
    st.dataframe(exp.astype(float).round(4)); st.caption('Free delivery minus control, 95% CI, Welch t-test.')
    st.json({k:round(float(v),4) for k,v in checks.items()})
    st.subheader('Novelty check: night orders per assigned user'); st.line_chart(weekly[['control','free_delivery']])
    st.bar_chart(weekly.lift_pct)
with tabs[4]:
    for n,title,q,df in ans:
        with st.expander(f'Q{n}. {title}',expanded=True):
            st.dataframe(df,hide_index=True); st.code(q,language='sql')
with tabs[5]: st.markdown((ROOT/'docs/DATA_QUALITY.md').read_text())
with tabs[6]:
    st.subheader('Do night users order more in the day too?')
    st.dataframe(hg)
    st.info(f"Day orders per user changed by {hw['diff']:+.3f} more for night users than others (95% CI {hw['low']:+.3f} to {hw['high']:+.3f}). This is not randomised: night users chose themselves, so it is not proof of cause.")
    st.subheader('4-week night demand forecast')
    st.caption(f'Night orders, next 28 days. Weekday average of the last 4 weeks; 14-day holdout error {err:.1f}%.')
    st.line_chart(fc); st.dataframe(fc.resample('W').sum())
with tabs[7]:
    st.caption('Rule-based (not an AI model). Since launch only. Try: "night margin by city", "aov by week in Mumbai".')
    text=st.text_input('Question').lower()
    if text:
        metric=next((v for k,v in {'margin':'margin_per_order','aov':'aov','gmv':'gmv','on-time':'on_time','on time':'on_time','order':'orders'}.items() if k in text),None)
        by=next((v for k,v in {'by city':'city','by store':'store_id','by week':'week','by hour':'hour','by group':'grp'}.items() if k in text),'period')
        if not metric: st.warning('Ask about margin, AOV, GMV, on-time or orders.')
        else:
            d=post
            for c in post.city.unique():
                if c.lower() in text: d=d[d.city==c]
            p=re.search(r'\b(night|day)\b',text)
            if p: d=d[d.period==p[1]]
            st.dataframe(summary(d,by)[[metric]])
    sql=st.text_area('Or run SQL (table: fact)','SELECT city, count(*) orders FROM fact GROUP BY 1')
    if st.button('Run SQL'):
        if not sql.strip().lower().startswith(('select','with')): st.error('Read-only: SELECT queries only.')
        else:
            try: st.dataframe(pd.read_sql(sql,db))
            except Exception as ex: st.error(str(ex))
with tabs[8]: st.markdown((ROOT/'docs/AI_JUDGMENT.md').read_text())
