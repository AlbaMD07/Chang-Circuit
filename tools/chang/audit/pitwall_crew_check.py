"""Every pit-wall engineer (the shared animatedcharacters layer) against each mode's team stands, in pit_1's frame (lesson 37).
    python pitwall_crew_check.py <erp>"""
import sys, numpy as np, collections
from egoformats import bxml
from egoformats.erp import Erp
from kuwaitpkg.aigen import ts_knots
from kuwaitpkg.pkgfmt import Pkg, get_path
import pit_space as PS
res=Erp.read(sys.argv[1]).resources
K=ts_knots(bxml.parse(next(r for r in res if r.name.endswith('_ai_track.trackspacespline')).fragments[0].data()))
F=PS.PitFrame(np.array(K['pit_1'])[:,[0,2]])
L=collections.defaultdict(list)
for r in res:
    nm=r.name.split('/')[-1]
    if not (('garages' in nm or 'animatedcharacters' in nm) and nm.endswith('.layer')): continue
    try: its=get_path(Pkg.parse(r.fragments[0].data()).root,'instances').items
    except Exception: continue
    for it in its:
        n=get_path(it,'name').text().split('$')[-1]
        if not (n.startswith('pit_perch') or n.startswith('PitWallCharacter') or n.startswith('TimingBoard')): continue
        M=np.array(get_path(it,'overrides.WorldObject.transform').as_floats()).reshape(4,4)
        i,s,lat,d=F.at(M[3,[0,2]]); L[nm.replace('buriram-','')].append((round(s,1),n))
crew=sorted(s for s,n in L['animatedcharacters.layer'])
print('crew s:',crew)
for k,v in sorted(L.items()):
    if 'garages' not in k: continue
    st=sorted(s for s,n in v)
    on=[min(abs(c-x) for x in st) for c in crew]
    print(f"{k:42s} stands {len(st):2d}  crew on a stand (<0.5 m): {sum(o<0.5 for o in on)}/{len(crew)}  stands without crew: {sum(min(abs(c-x) for c in crew)>0.5 for x in st)}  stands s {st}")
