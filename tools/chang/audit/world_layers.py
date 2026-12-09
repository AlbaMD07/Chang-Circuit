"""Each world's garage and crew layers (lesson 37).  python world_layers.py <erps...>"""
import sys
from egoformats.erp import Erp
from kuwaitpkg.pkgfmt import Pkg
for p in sys.argv[1:]:
    for r in Erp.read(p).resources:
        if r.type != "World": continue
        L=[str(v.value).split('/')[-1] for v in Pkg.parse(r.fragments[0].data()).root.get("layers").items]
        g=[x for x in L if 'garages' in x]; a=[x for x in L if 'animatedcharacters' in x]
        print(r.name.split('/')[-1][:60], '| garages:', ','.join(x.replace('buriram-','') for x in g), '| crew:', ','.join(x.replace('buriram-','') for x in a))
