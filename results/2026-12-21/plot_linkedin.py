import pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as md
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":15,"axes.spines.top":False,"axes.spines.right":False,
  "axes.edgecolor":"#bbbbbb","xtick.color":"#666666","ytick.color":"#666666","axes.labelcolor":"#666666"})
TXT,SUB,BLUE,ORANGE="#191919","#666666","#257de0","#f47230"
df=pd.read_pickle("df.pkl").set_index("time")
r=df[["a_P","chg_P","panelB_C","air_C"]].rolling("30s").mean()
fig,(a1,a2)=plt.subplots(2,1,figsize=(12,13.5),sharex=True,gridspec_kw={"height_ratios":[1.25,1]})
fig.subplots_adjust(top=0.84,bottom=0.09,left=0.1,right=0.84,hspace=0.28)
fig.text(0.1,0.95,"How much of the sun's power reaches my battery?",fontsize=26,weight="bold",color=TXT)
fig.text(0.1,0.915,"Solar test station, first sunny run · 21 Dec 2026, 08:52–10:56 · 1 reading per second, calibrated",fontsize=14,color=SUB)
on=df.relay_on>0
for a in (a1,a2):
    a.grid(axis="y",color="#e6e6e6",lw=1); a.set_axisbelow(True)
a1.fill_between(r.index,r.chg_P,r.a_P,where=r.a_P>r.chg_P,color="#dddddd",lw=0)
a1.plot(r.index,r.a_P,color=BLUE,lw=2.2); a1.plot(r.index,r.chg_P,color=ORANGE,lw=2.2)
e=r.index[-1]
a1.text(e,r.a_P.iloc[-1]+0.02,"  Panel output",color=TXT,va="bottom",fontsize=14)
a1.text(e,r.chg_P.iloc[-1]-0.02,"  Delivered by\n  the charger",color=TXT,va="top",fontsize=14)
a1.set_ylabel("Power (W)"); a1.set_ylim(0,1.0)
a1.set_title("87–89% of the panel's power gets through the charger in full sun",loc="left",fontsize=17,color=TXT,pad=12)
a1.annotate("Moved into\ndirect sun",xy=(pd.Timestamp("2026-12-21 09:20:30"),0.66),xytext=(pd.Timestamp("2026-12-21 08:56"),0.80),
  fontsize=13,color=SUB,arrowprops=dict(arrowstyle="-",color="#999999"))
a1.annotate("Battery reached 4.0 V,\nload switched on",xy=(pd.Timestamp("2026-12-21 10:45:30"),0.705),xytext=(pd.Timestamp("2026-12-21 10:20"),0.38),
  fontsize=13,color=SUB,arrowprops=dict(arrowstyle="-",color="#999999"))
a1.annotate("Grey gap = power lost\nin the charger (~12%)",xy=(pd.Timestamp("2026-12-21 09:50"),0.69),xytext=(pd.Timestamp("2026-12-21 09:40"),0.38),fontsize=13,color=SUB,arrowprops=dict(arrowstyle="-",color="#999999"))
a2.plot(r.index,r.panelB_C,color=ORANGE,lw=2.2); a2.plot(r.index,r.air_C,color=BLUE,lw=2.2)
a2.text(e,r.panelB_C.iloc[-1],"  Panel (back)",color=TXT,va="center",fontsize=14)
a2.text(e,r.air_C.iloc[-1],"  Air",color=TXT,va="center",fontsize=14)
a2.set_ylabel("Temperature (°C)"); a2.set_ylim(15,62)
a2.set_title("In the sun the panel runs up to 28 °C hotter than the air",loc="left",fontsize=17,color=TXT,pad=12)
a2.xaxis.set_major_formatter(md.DateFormatter("%H:%M"))
fig.text(0.1,0.025,"Pico 2 W · 5× INA219 (calibrated, ±0.1 mA) · CN3791 MPPT charger · DS18B20 · AHT20 · Python/pandas",fontsize=12,color=SUB)
fig.savefig("linkedin_2026-12-21.png",dpi=100)
