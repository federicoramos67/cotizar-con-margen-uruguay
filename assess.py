"""Temporal backtest for verified ARCE paper awards. Run after extract and verify."""
import numpy as np,pandas as pd
from pathlib import Path
START='2025-07-01'
STOP='2025-12-01'
MIN_HISTORY=8
K=10
WINDOW=180
def normalize(a,t):
 a=a[(a['check']=='matched')&(a['format']=='A4')&(a['size']=='500 HOJA')&(a['presentation'].isin(['PAQUETE','RESMA']))].copy()
 # The archive has publication events, not when a revised price became known to bidders.
 a['published']=pd.to_datetime(a.published,utc=True).dt.normalize()
 a['awarded_value']=a.actual*a.awarded_quantity
 # Exclude duplicate publication versions for a particular award/line conservatively.
 n=a.groupby(['ocid','item','award_id']).published.transform('size')
 a=a[n==1]
 grouped=a.groupby(['ocid','item'],as_index=False).agg(published=('published','max'),awarded_quantity=('awarded_quantity','sum'),awarded_value=('awarded_value','sum'),source=('source','first'))
 grouped['actual']=grouped.awarded_value/grouped.awarded_quantity
 t=t.copy()
 for c in ['deadline','snapshot']:t[c]=pd.to_datetime(t[c],utc=True,errors='coerce')
 t=t[(t.snapshot<t.deadline)&(t.offered_qty>0)].sort_values('snapshot')
 # Discard changes to the requested closing day: do not reconstruct it with later information.
 consistent=(t.groupby('ocid').item.transform('nunique')==1)&(t.groupby('ocid').deadline.transform('nunique')==1)&(t.groupby('ocid').offered_qty.transform('nunique')==1)
 t=t[consistent].drop_duplicates(['ocid','item'],keep='last')
 t['deadline']=t.deadline.dt.normalize()
 return grouped[grouped.groupby('ocid').item.transform('nunique')==1].merge(t[['ocid','deadline','method','offered_qty']],on='ocid',validate='one_to_one').query('published >= deadline').sort_values(['deadline','ocid'])
def backtest(d):
 rows=[]
 for it in d[(d.deadline>=START)&(d.deadline<STOP)].itertuples():
  h=d[d.published<it.deadline].copy()
  if len(h)<MIN_HISTORY:continue
  med=h.actual.median()
  x=h[h.published>=it.deadline-pd.Timedelta(days=WINDOW)].copy()
  x['distance']=abs(np.log(x.offered_qty/it.offered_qty))
  peers=x.sort_values(['distance','published','ocid'],ascending=[True,False,True]).head(K) if len(x)>=MIN_HISTORY else h
  lo,hi=peers.actual.quantile([.25,.75])
  rows.append(dict(ocid=it.ocid,deadline=it.deadline,publication=it.published,method=it.method,qty=it.offered_qty,actual=it.actual,base=med,model=peers.actual.median(),p25=lo,p75=hi,known=len(h),peers=len(peers),train_last=peers.published.max(),source=it.source))
 p=pd.DataFrame(rows)
 if not p.empty:assert (p.train_last<p.deadline).all() and (p.publication>=p.deadline).all() and p.ocid.is_unique
 return p
def report():
 a=pd.read_csv('checked_awards.csv',dtype={'item':str})
 t=pd.read_csv('raw_tenders.csv',dtype={'item':str})
 d=normalize(a,t); p=backtest(d)
 d.to_csv('verified_sample.csv',index=False);p.to_csv('backtest.csv',index=False)
 print('verificación exacta / comparables con fechas / prueba:',len(a.query("check == 'matched' and format == 'A4' and size == '500 HOJA' and presentation in ['PAQUETE','RESMA']")),len(d),len(p))
 if p.empty:return
 for c in ['base','model']:print('MAE',c,(p[c]-p.actual).abs().mean())
 print('inside',p.actual.between(p.p25,p.p75).sum(),'N',len(p),'range calendar',p.deadline.min(),p.deadline.max())
 print('methods',p.method.value_counts().to_dict());print(p[['ocid','deadline','qty','actual','base','model','p25','p75']].round(2).to_string(index=False))
if __name__=='__main__':report()
