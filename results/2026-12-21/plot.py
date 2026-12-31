import pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as md
df = pd.read_pickle("df.pkl"); t=df.time
fig,ax = plt.subplots(4,1,figsize=(11,11),sharex=True)
on = df.relay_on>0
for a in ax:
    a.fill_between(t,0,1,where=on,transform=a.get_xaxis_transform(),color="#f2c14e",alpha=.25,lw=0); a.grid(alpha=.3)
ax[0].plot(t,df.ref_I,label="ref I_sc (light)",lw=.8,color="#555"); ax[0].plot(t,df.a_I,label="panel A in",lw=.8,color="#1f6fb4")
ax[0].plot(t,df.bat_I,label="battery (+ = charging)",lw=.8,color="#2a9d5c"); ax[0].plot(t,df.load_I,label="load",lw=.8,color="#c8553d")
ax[0].set_ylabel("mA"); ax[0].legend(fontsize=8,loc="upper left")
r=df.set_index("time")[["a_P","chg_P"]].rolling("60s").mean(); eff=100*r.chg_P/r.a_P
ax[1].plot(r.index,eff.where(r.a_P>0.1),color="#7b4fa0",lw=.9); ax[1].set_ylabel("charger eff %\n(60 s avg, A>0.1 W)"); ax[1].set_ylim(70,95)
ax[2].plot(t,df.bat_vbus,color="#2a9d5c",lw=.8,label="battery V"); ax[2].axhline(4.0,ls="--",c="k",lw=.6); ax[2].axhline(3.7,ls="--",c="k",lw=.6)
ax[2].plot(t,df.b_V-2.6,color="#e07a1f",lw=.8,label="panel B Voc − 2.6 V"); ax[2].set_ylabel("V"); ax[2].legend(fontsize=8,loc="lower left")
ax[3].plot(t,df.panelB_C,label="panel B back",color="#c8553d",lw=.8); ax[3].plot(t,df.air_C,label="air (AHT20)",color="#1f6fb4",lw=.8)
ax[3].plot(t,df.pico_C,label="pico (in box)",color="#555",lw=.8); ax[3].axhline(40,ls=":",c="r",lw=.8); ax[3].set_ylabel("°C"); ax[3].legend(fontsize=8,loc="upper left")
ax[3].xaxis.set_major_formatter(md.DateFormatter("%H:%M"))
fig.suptitle("Solar station run 2026-12-21 (v0.2, calibrated) — shaded = relay ON")
fig.tight_layout(); fig.savefig("run_2026-12-21.png",dpi=110)
