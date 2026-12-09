"""The player's car setup from a kmtrec recording (packet 5, F1 25 CarSetupData, 50 bytes a car).
    PYTHONPATH=<kmt>/tools/telemetry python rec_setup.py <rec.kmtrec>..."""
import sys, struct, collections
from kmttelemetry.recording import packets
F = struct.Struct("<BBBBffffBBBBBBBBBffffBf")
names="fwing rwing on_thr off_thr f_camber r_camber f_toe r_toe f_susp r_susp f_arb r_arb f_rh r_rh brk_press brk_bias eng_brk rl_p rr_p fl_p fr_p ballast fuel".split()
for p in sys.argv[1:]:
    head, pk = packets(p); seen = collections.Counter()
    for t, b in pk:
        if len(b) > 29 and b[6] == 5:
            pc = b[27]; v = F.unpack_from(b, 29 + pc * 50)
            seen[tuple(round(x, 2) for x in v[:-1])] += 1
    print(p.split('/')[-1])
    for v, n in seen.most_common(3):
        print(n, dict(zip(names, v)))
