import sys, re, pandas as pd, numpy as np
log, calf = sys.argv[1], sys.argv[2]
df = pd.read_csv(log, comment="#")
df = df[pd.to_numeric(df.seq, errors="coerce").notna()].astype(float)
df["time"] = pd.Timestamp("2026-12-21 08:51:55") + pd.to_timedelta(df.t_ms, unit="ms")
cal = {int(b):(float(g),float(o)) for b,g,o in re.findall(r"(\d): \{role: \w+, gain: ([\d.]+), offset_mV: ([-\d.]+)", open(calf).read())}
for ch,b in {"ref":1,"a":2,"bat":3,"load":4,"b":5}.items():
    g,o = cal[b]; df[ch+"_I"] = g*(df[ch+"_vshunt"]-o)/0.1; df[ch+"_V"] = df[ch+"_vbus"]+df[ch+"_vshunt"]/1000
df["a_P"] = df.a_V*df.a_I/1000; df["bat_P"] = df.bat_vbus*df.bat_I/1000; df["load_P"]=df.load_vbus*df.load_I/1000
df["chg_P"] = df.bat_P + df.load_P          # power leaving the CN3791 (to battery + load)
print("rows",len(df),"span",df.time.iloc[0].strftime("%H:%M:%S"),"-",df.time.iloc[-1].strftime("%H:%M:%S"),
      "gaps>1.5s",int((df.t_ms.diff()>1500).sum()),"seq jumps",int((df.seq.diff()!=1).sum()-1))
print("NaN per col:", df.isna().sum()[lambda s:s>0].to_dict())
sw = df.relay_on.diff().fillna(0)!=0
print("relay switches", int(sw.sum()))
for t,r,v in df.loc[sw,["time","relay_on","bat_vbus"]].itertuples(index=False): print("  ",t.strftime("%H:%M:%S"),"->",int(r),"bat",v)
dt = df.t_ms.diff().fillna(1000)/1000
Ea = (df.a_P*dt).sum()/3600; Ech=(df.chg_P*dt).sum()/3600; Eload=(df.load_P*dt).sum()/3600
Ebat_in=(df.bat_P.clip(lower=0)*dt).sum()/3600; Ebat_out=(-df.bat_P.clip(upper=0)*dt).sum()/3600
print(f"panel A energy {Ea*1000:.0f} mWh; charger out {Ech*1000:.0f} mWh (eff {100*Ech/Ea:.1f}%); battery in {Ebat_in*1000:.0f} out {Ebat_out*1000:.0f} mWh; load {Eload*1000:.0f} mWh")
m = df.set_index("time").resample("10min").mean(numeric_only=True)
m["eff"] = 100*m.chg_P/m.a_P; m["A/ref"]=m.a_I/m.ref_I
print(m[["ref_I","a_V","a_I","a_P","bat_vbus","bat_I","load_I","eff","A/ref","b_V","panelB_C","air_C","pico_C","relay_on"]].round(3).to_string())
# efficiency vs input power bins
d = df[df.a_P>0.02].copy(); d["bin"]=pd.cut(d.a_P,[0.02,0.1,0.2,0.4,0.6,0.8,1.2])
print((d.groupby("bin",observed=True).apply(lambda g: pd.Series({"n":len(g),"eff%":100*g.chg_P.sum()/g.a_P.sum(),"a_V":g.a_V.mean()}))).round(2))
# Voc vs T controlling for light: Voc = c + kT*T + kL*ln(Iref)
d = df[df.ref_I>20]
X = np.c_[np.ones(len(d)), d.panelB_C, np.log(d.ref_I)]
c,kT,kL = np.linalg.lstsq(X, d.b_V, rcond=None)[0]
print(f"Voc model: kT={kT*1000:.1f} mV/C, kL={kL*1000:.0f} mV per ln(I); naive slope {np.polyfit(d.panelB_C,d.b_V,1)[0]*1000:.1f} mV/C")
print("panelB-air max", round((df.panelB_C-df.air_C).max(),1), "pico max", df.pico_C.max(), "panelB max", df.panelB_C.max(), "air max", df.air_C.max())
print("closure (bat+load-chg) not measurable directly; bat+load when relay on mean:", round((df[df.relay_on==1].bat_I+df[df.relay_on==1].load_I).mean(),1))
df.to_pickle("df.pkl")  # used by plot.py
