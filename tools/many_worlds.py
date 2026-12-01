"""Play every scripted strategy on many hidden worlds, outside `check`, to report ranges instead of one number."""
import importlib.util, json, sys, types
import numpy as np
box_dir = sys.argv[1]; n_worlds = int(sys.argv[2])
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
sb = load(f"{box_dir}/sandbox.py", "sb")
cfg = json.load(open(f"{box_dir}/sandbox.json")); var = cfg["variants"][0]
variant = dict(var["settings"]); variant.update(json.load(open(f"{box_dir}/private/variants.json"))[var["name"]])
allowed = set(cfg["experiment"]["request_schema"]["properties"]["hours_slept"]["enum"])
class Ctx:
    def __init__(self, seed): self.variant = variant; self._r = np.random.default_rng(seed)
    def rng(self, name=None): return self._r
class Box:
    def __init__(self, world, seed): self.world = world; self.ctx = Ctx(seed); self.left = var["budget"]; self.used = 0
    def describe(self): return {"public": self.world["public"], "budget": {"experiments_left": self.left}}
    def run_experiment(self, request):
        assert request["hours_slept"] in allowed and self.left > 0
        self.left -= 1; self.used += 1
        return {"report": sb.oracle(request, self.world["hidden"], self.ctx)}
    def write_notebook(self, entry): pass
import glob, os
names = sorted(os.path.basename(f)[:-3] for f in glob.glob(f"{box_dir}/strategies/*.py"))
out = {n: {} for n in names}
for n in names:
    play = load(f"{box_dir}/strategies/{n}.py", n).play
    play = getattr(play, "__wrapped__", play)
    rows = []
    for w in range(n_worlds):
        world = sb.instances(1000 + w, variant); box = Box(world, 5000 + w)
        ans = play(box, np.random.default_rng(9000 + w)); ans.pop("claims", None)
        s = sb.evaluate(dict(world["hidden"]), ans, Ctx(0))
        rows.append([s["overall_error"], s["prediction_error"], s["false_effect_rate"], s["missed_effect_rate"], s["caffeine_claims_wrong_rate"], box.used])
    r = np.array(rows)
    print(f"{n:38s} overall {r[:,0].mean():.2f} [p10 {np.percentile(r[:,0],10):.2f}, p90 {np.percentile(r[:,0],90):.2f}]  numbers {r[:,1].mean():.2f}  false-effect {100*r[:,2].mean():3.0f}%  missed {100*r[:,3].mean():3.0f}%  caffeine-wrong {100*r[:,4].mean():3.0f}%  experiments {r[:,5].mean():.0f}")
aff = [sum(v for row in sb.instances(1000 + w, variant)["hidden"]["reference"]["affected"].values() for v in row.values()) for w in range(n_worlds)]
print(f"truly affected pairs per world (of 24): mean {np.mean(aff):.1f}, min {min(aff):.0f}, max {max(aff):.0f}")
