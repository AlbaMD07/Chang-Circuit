"""(Delhi's tools/delhi/deliver.py, copied.) Split a built file at 400 MiB (the user's rule), sha256 of the whole and of each part, DELIVERY.json.
    python deliver.py <file> <out dir>"""
import hashlib, json, sys
from pathlib import Path
PART = 400 * 1024 * 1024
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
rep = {"file": src.name, "bytes": src.stat().st_size, "sha256": sha(src), "parts": []}
with open(src, "rb") as f:
    i = 0
    while True:
        b = f.read(PART)
        if not b: break
        p = out / f"{src.name}.part{i}"; p.write_bytes(b)
        rep["parts"].append({"name": p.name, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}); i += 1
names = " + ".join(f'"{x["name"]}"' for x in rep["parts"])
rep["windows"] = [f'copy /b {names} "{src.name}"', f'certutil -hashfile "{src.name}" SHA256']
(out / "DELIVERY.json").write_text(json.dumps(rep, indent=1) + "\n")
print(json.dumps(rep, indent=1))
