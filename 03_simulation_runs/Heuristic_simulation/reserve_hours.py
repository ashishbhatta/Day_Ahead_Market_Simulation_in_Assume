# Reserve availability hours from the validated dispatch (R3 C8 / R4 C4).
# idle = neither charging nor discharging; nodis = not discharging;
# *_soc = additionally enough stored energy to deliver 100 MW for 1 h.
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
# project folder = first parent containing 04_simulation_outputs (works wherever the project is placed)
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())
OUT = ROOT / "04_simulation_outputs"   # ASSUME results (<case>_iex_dam) and summaries
rows={}
for m,mo in [('jan',1),('jun',6)]:
  for t in ['psh','bess']:
    su=pd.read_csv(HERE/f'iex2026_{m}_{t}/storage_units.csv').iloc[0]
    d=pd.read_csv(OUT/f'iex2026_{m}_{t}_iex_dam/unit_dispatch.csv',parse_dates=['time'])
    s=d[(d.unit==su['name'])&(d.time.dt.month==mo)]
    h=0.25; p=s.power.fillna(0); soc=s.soc.astype(float)
    idle=p.abs()<1e-6; nodis=p<=1e-6
    e_dis=(soc-su.min_soc)*su.capacity*su.efficiency_discharge   # MWh deliverable
    ok1=e_dis>=100-1e-6
    rows[(t,m)]=dict(blocks=len(s),idle=idle.sum()*h,charging=(p<-1e-6).sum()*h,discharging=(p>1e-6).sum()*h,
        nodis=nodis.sum()*h,nodis_soc=(nodis&ok1).sum()*h,idle_soc=(idle&ok1).sum()*h)
df=pd.DataFrame(rows).T; print(df.to_string())

for t in ['psh','bess']:
  for c in ['idle','nodis','nodis_soc','idle_soc']:
    a=(df.loc[(t,'jan'),c]+df.loc[(t,'jun'),c])*345/61
    print(f'{t:5s}{c:10s}{a:9.1f} h/yr  32p {a*1e5*0.32/1e6:6.1f}  60p {a*1e5*0.60/1e6:6.1f} M NPR')
# save annual table (345 operating days, 61 simulated days)
out=[]
for t in ['psh','bess']:
  for c in ['idle','nodis','nodis_soc','idle_soc']:
    a=(df.loc[(t,'jan'),c]+df.loc[(t,'jun'),c])*345/61
    out.append(dict(tech=t,definition=c,annual_hours=round(a,1),rev_32p_MNPR=round(a*0.032,1),rev_60p_MNPR=round(a*0.06,1)))
pd.DataFrame(out).to_csv(OUT/'reserve_hours.csv',index=False)
df.to_csv(OUT/'reserve_hours_monthly.csv')
