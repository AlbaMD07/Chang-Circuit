# Copied from Brno's tools/brno/audit/lanecheck_brno.py (itself KMT's pitlane_checklist/lanecheck.py, whole lane), Article 12; unchanged.
import json, sys, numpy as np, collections
from matplotlib.path import Path as MP
from egoformats.erp import Erp
from egoformats import bxml
from kuwaitpkg.aigen import ts_knots, load_spline
A=sys.argv[2]
rows=json.load(open(A+"/kmt_pitmeasure.json")); ms=np.array([r["s"] for r in rows]); wr=np.array([r["wall_r"] for r in rows]); ar=np.array([r["asph_r"] for r in rows]); al=np.array([r["asph_l"] for r in rows]); wl=np.array([r["wall_l"] for r in rows])
res=Erp.read(sys.argv[1]).resources
K=ts_knots(bxml.parse(next(r for r in res if r.name.endswith('_ai_track.trackspacespline')).fragments[0].data()))
pit=np.array(K['pit_1'])[:,[0,2]]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pit,axis=0),axis=1))]
doc=bxml.parse(next(r for r in res if r.name.endswith('.trackspacedata')).fragments[0].data())
P=[];M=[]
for vl in doc.root.elements("VolumeList"):
    for v in vl.elements():
        g=v.find("Gates").elements(); pt=lambda a,k: np.array([float(c) for c in g[a].get(f"point{k}").split(",")])[[0,2]]
        (P if vl.get("type")=="pit" else M).append(MP(np.array([pt(0,1),pt(0,4),pt(1,4),pt(1,1)])))
inP=lambda q: any(m.contains_point(q) for m in P); inM=lambda q: any(m.contains_point(q) for m in M)
intr=[]; nn=collections.defaultdict(list)
for ss in np.arange(100,s[-1]-10,2.0):          # Brno: the whole lane (KMT's stopped at 1,200 m)
    i=np.searchsorted(s,ss); p=pit[i]; t=pit[min(i+1,len(pit)-1)]-pit[i-1]; t/=np.linalg.norm(t); nr=np.array([t[1],-t[0]])
    k=int(np.argmin(abs(ms-ss)))
    lane_edge=min(ar[k], wr[k])
    mo=[off for off in np.arange(0, lane_edge, 0.1) if inM(p+off*nr)]
    if mo and wr[k]<30 and wr[k]-min(mo)>0.5: intr.append((int(ss), round(wr[k]-min(mo),1)))
    for off in np.arange(-min(al[k],wl[k])+0.1, min(ar[k],wr[k])-0.1, 0.5):
        q=p+off*nr
        if not inP(q) and not inM(q): nn[int(ss)].append(round(float(off),1))
print("main zone more than 0.5 m in from a standing wall over the lane (s, m):", len(intr), intr[:12])
print("lane asphalt in no zone, 0.5 m grid:", sum(len(v) for v in nn.values()), "points at", len(nn), "places:", {k:(min(v),max(v)) for k,v in list(nn.items())[:14]})

def runs(v):
    out=[]
    for x in sorted(v):
        if out and x-out[-1][1]<=4: out[-1][1]=x
        else: out.append([x,x])
    return out
print("  as runs of s:", [(a,b,max(m for q,m in intr if a<=q<=b)) for a,b in runs([q for q,_ in intr])])
