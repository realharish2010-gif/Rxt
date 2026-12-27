"""Temporary, on this branch only: the raw distances of one photo, to see how many spots it gives (nothing is saved to the repo)."""
import pathlib, sys, time, json
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import photo_places as pp, photo_measure as pm, ready_places as rp
ph, t = sys.argv[1], time.time()
info = pp._get(pp.API + "assets?t=hdris").json()[ph]
s = pp.read(pp.download(ph, "/tmp", "4k"))
real, got = pm.world, {}
def world(inv, eye, say=print):
    got.update(inv=inv, eye=eye)
    return real(inv, eye, say=say)
pm.world = world
found = pp.measure(s, pm.Nets(pm.fetch_nets(rp.home() / "nets")), (info.get("attributes") or {}).get("time_of_day"))
v = pm.views(found["shape"], found["s"], found["block"], most=6)
print("RESULT", ph, pp.type_of(ph, info), len(v), "spots", [(x["az"], x["away"], x["room"]) for x in v], round(time.time() - t), "s")
np.savez_compressed(f"look_{ph}.npz", s=np.minimum(cv2.resize(found["s"], (2048, 1024), interpolation=cv2.INTER_AREA), 60000).astype(np.float16), inv=got["inv"].astype(np.float16),
                    eye=got["eye"], block=json.dumps(found["block"]))
