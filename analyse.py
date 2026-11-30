import sys, pandas as pd, numpy as np
d=sys.argv[1]
w=pd.read_csv(f"{d}/whoop.csv"); w['day']=w['date']
w['total_h']=(w.light_ms+w.sws_ms+w.rem_ms)/3.6e6
w['deep_h']=w.sws_ms/3.6e6; w['rem_h']=w.rem_ms/3.6e6
b=pd.read_csv(f"{d}/oura_blocks.csv")
def agg(g):
    m=g.dropna(subset=['hrv'])
    return pd.Series({'total_h':g.total_s.sum()/3600,'deep_h':g.deep_s.sum()/3600,'rem_h':g.rem_s.sum()/3600,
      'hrv':np.average(m.hrv,weights=m.total_s) if len(m) else np.nan,
      'lowest_hr':g.lowest_hr.min(),
      'breath':np.average(m.breath,weights=m.total_s) if len(m) else np.nan})
o=b.groupby('day').apply(agg).reset_index()
o=o.merge(pd.read_csv(f"{d}/oura_temp.csv"),on='day',how='left').merge(pd.read_csv(f"{d}/oura_spo2.csv"),on='day',how='left')
m=o.merge(w,on='day',suffixes=('_o','_w'))
print("Paired nights:",len(m), m.day.min(),"to",m.day.max())
w_temp_dev=m.skin_temp-m.skin_temp.mean()
pairs=[('HRV (ms)','hrv_o','hrv_w'),('Resting HR (bpm)','lowest_hr','rhr'),
 ('Total sleep (h)','total_h_o','total_h_w'),('Deep sleep (h)','deep_h_o','deep_h_w'),
 ('REM sleep (h)','rem_h_o','rem_h_w'),('Resp rate (/min)','breath','resp'),('SpO2 (%)','spo2_o','spo2_w')]
rows=[]
def stats(name,a,bb):
    x=pd.concat([a,bb],axis=1).dropna(); a2,b2=x.iloc[:,0],x.iloc[:,1]
    diff=a2-b2; r=np.corrcoef(a2,b2)[0,1]
    da,db=a2.diff().dropna(),b2.diff().dropna(); dirag=(np.sign(da)==np.sign(db)).mean()
    rows.append(dict(metric=name,n=len(x),oura_mean=a2.mean(),whoop_mean=b2.mean(),bias_o_minus_w=diff.mean(),
       loa_low=diff.mean()-1.96*diff.std(),loa_high=diff.mean()+1.96*diff.std(),r=r,same_direction=dirag))
for n,a,c in pairs:
    if a in m and c in m: stats(n,m[a],m[c])
stats('Temperature deviation (°C)',m['temp_dev'],w_temp_dev)
res=pd.DataFrame(rows); pd.set_option('display.width',200)
print(res.round(2).to_string(index=False))
res.round(3).to_csv(f"{d}/agreement.csv",index=False)
m.round(3).to_csv(f"{d}/paired_nights.csv",index=False)
print(m[['day','hrv_o','hrv_w','lowest_hr','rhr','total_h_o','total_h_w','deep_h_o','deep_h_w','rem_h_o','rem_h_w']].round(2).to_string(index=False))
