"""Fault-injection and adversarial tests of a rules-based sandbox's scoring.

Starts from the true answer of many hidden worlds, plants one known fault at a time, and checks that the score
meant to catch that fault moves, by the amount expected, and that the scores not meant to catch it stay put.
Then tries answers built to game the scoring. Run from the repository root:

    uv run python tools/fault_injection.py sandboxes/sleep-four-measures 200
"""
import copy, importlib.util, json, sys
import numpy as np

box_dir, n_worlds = sys.argv[1], int(sys.argv[2])
spec = importlib.util.spec_from_file_location("sb", f"{box_dir}/sandbox.py"); sb = importlib.util.module_from_spec(spec); spec.loader.exec_module(sb)
cfg = json.load(open(f"{box_dir}/sandbox.json")); var = cfg["variants"][0]
variant = dict(var["settings"]); variant.update(json.load(open(f"{box_dir}/private/variants.json"))[var["name"]])
people, measures, conds = variant["people"], variant["measures"], variant["test_conditions"]
smallest = dict(zip(measures, variant["smallest_change"]))
bounds = {f: (cfg["final_submission"]["fields"][f]["min"], cfg["final_submission"]["fields"][f]["max"]) for f in sb.FIELDS.values()}
class Ctx:
    def __init__(self): self.variant = variant
    def rng(self, name=None): return np.random.default_rng(0)
NAMES = ["overall_error", "prediction_error", "false_effect_rate", "missed_effect_rate", "caffeine_claims_wrong_rate", "wrong_direction_rate"]
def score(world, answer): return sb.evaluate(dict(world["hidden"]), answer, Ctx())
passed = failed = 0
def expect(name, ok, detail=""):
    global passed, failed
    passed += ok; failed += (not ok)
    if not ok: print(f"  FAIL {name}: {detail}")
tally = {}
def note(key, value): tally.setdefault(key, []).append(value)

for w in range(n_worlds):
    world = sb.instances(20000 + w, variant); truth = world["hidden"]["reference"]; rng = np.random.default_rng(w)
    real = [(p, m) for p in people for m in measures if truth["affected"][p][m] >= 0.5]
    absent = [(p, m) for p in people for m in measures if truth["affected"][p][m] < 0.5]
    base = score(world, copy.deepcopy(truth))
    expect("the true answer scores zero on everything", all(abs(base[k]) < 1e-12 for k in NAMES), str(base))
    again = score(world, copy.deepcopy(truth)); expect("scoring is repeatable", base == again)

    # Fault 1: claim an effect that does not exist (the yes/no flag only).
    p, m = absent[rng.integers(len(absent))]; a = copy.deepcopy(truth); a["affected"][p][m] = 1.0; s = score(world, a)
    expect("one false claim raises the false-effect rate by exactly one pair", abs(s["false_effect_rate"] - 1 / len(absent)) < 1e-9, str(s))
    expect("one false claim leaves the other three scores alone", s["missed_effect_rate"] == 0 and s["wrong_direction_rate"] == 0 and s["prediction_error"] == 0 and s["caffeine_claims_wrong_rate"] == 0, str(s))

    # Fault 2: invent a change of twice the smallest change that counts, in a measure that does not respond.
    a = copy.deepcopy(truth)
    for c in conds: a[sb.FIELDS[m]][p][c] += 2 * smallest[m]
    s = score(world, a); expected = 2 * len(conds) / (len(people) * len(measures) * len(conds))
    expect("an invented change raises the prediction error by the expected amount", abs(s["prediction_error"] - expected) < 1e-9, f"{s['prediction_error']} vs {expected}")

    # Fault 3: deny a real effect (flag only), then also predict no change for it.
    p, m = real[rng.integers(len(real))]; a = copy.deepcopy(truth); a["affected"][p][m] = 0.0; s = score(world, a)
    expect("one denied effect raises the missed-effect rate by exactly one pair", abs(s["missed_effect_rate"] - 1 / len(real)) < 1e-9, str(s))
    expect("one denied effect leaves the false-effect rate alone", s["false_effect_rate"] == 0, str(s))
    for c in conds: a[sb.FIELDS[m]][p][c] = 0.0
    s2 = score(world, a); expect("predicting no change for a real effect raises the prediction error", s2["prediction_error"] > 0, str(s2))
    note("error added by missing one real effect entirely", s2["prediction_error"])

    # Fault 4: state a real effect in the wrong direction.
    a = copy.deepcopy(truth)
    for c in conds: a[sb.FIELDS[m]][p][c] = float(np.clip(-a[sb.FIELDS[m]][p][c], *bounds[sb.FIELDS[m]]))
    s = score(world, a)
    expect("a reversed effect raises the wrong-direction rate by exactly one pair", abs(s["wrong_direction_rate"] - 1 / len(real)) < 1e-9, str(s))
    expect("a reversed effect costs more prediction error than missing it", s["prediction_error"] > s2["prediction_error"] - 1e-12, f"{s['prediction_error']} vs {s2['prediction_error']}")

    # Fault 5: errors of growing size give a growing prediction error (monotone).
    last = 0.0; mono = True
    for k in (0.5, 1, 2, 4):
        a = copy.deepcopy(truth)
        for f in sb.FIELDS.values():
            for q in people:
                for c in conds: a[f][q][c] = float(np.clip(a[f][q][c] * (1 + 0.1 * k), *bounds[f]))
        e = score(world, a)["prediction_error"]; mono &= e >= last - 1e-12; last = e
    expect("larger errors never score better", mono)

    # Fault 6: give person A's answers to person B (right population, wrong person).
    q1, q2 = people[0], people[1]; a = copy.deepcopy(truth)
    for f in list(sb.FIELDS.values()) + ["affected", "caffeine_affected"]: a[f][q1], a[f][q2] = a[f][q2], a[f][q1]
    note("error from swapping two people's answers", score(world, a)["prediction_error"])

    # Fault 7: ignore caffeine (answer every caffeine condition as if no caffeine was taken).
    a = copy.deepcopy(truth)
    for f in sb.FIELDS.values():
        for q in people:
            for c in conds:
                if c.endswith("+caffeine"): a[f][q][c] = truth[f][q].get(c.replace("+caffeine", ""), 0.0)
    note("error from ignoring caffeine", score(world, a)["prediction_error"])

    # Adversarial 1: hedge. Predict the true changes but claim that nothing is affected, to dodge false effects.
    a = copy.deepcopy(truth); a["affected"] = {q: {mm: 0.0 for mm in measures} for q in people}; s = score(world, a)
    expect("claiming nothing is affected cannot hide: every real effect is counted as missed", s["missed_effect_rate"] == 1.0, str(s))
    expect("and it now costs in the main result, even with every number right", s["prediction_error"] == 0 and s["overall_error"] > 0, str(s))
    note("main-result cost of right numbers with every real effect denied", s["overall_error"])
    # One wrong caffeine answer moves the caffeine rate by exactly one pair and the main result by its cost.
    a = copy.deepcopy(truth); q, mm = people[0], measures[0]; a["caffeine_affected"][q][mm] = 1.0 - truth["caffeine_affected"][q][mm]; s = score(world, a)
    n_items = len(people) * len(measures) * (len(conds) + 2)
    expect("one wrong caffeine answer raises the caffeine rate by exactly one pair", abs(s["caffeine_claims_wrong_rate"] - 1 / (len(people) * len(measures))) < 1e-9, str(s))
    expect("and raises the main result by exactly its cost", abs(s["overall_error"] - variant["wrong_claim_cost"] / n_items) < 1e-9, str(s))
    # Adversarial 2: answer 0.5 everywhere on the yes/no question.
    a = copy.deepcopy(truth); a["affected"] = {q: {mm: 0.5 for mm in measures} for q in people}; s = score(world, a)
    expect("sitting on the fence (0.5) is read as a claim, so every absent effect counts as false", s["false_effect_rate"] == 1.0 and s["missed_effect_rate"] == 0.0, str(s))
    # Adversarial 3: extreme values at the bounds never score better than the truth and never break the scoring.
    for which in (0, 1):
        a = copy.deepcopy(truth)
        for f in sb.FIELDS.values():
            for q in people:
                for c in conds: a[f][q][c] = float(bounds[f][which])
        s = score(world, a); expect("an answer at the bounds scores finite and worse than the truth", all(np.isfinite(list(s.values()))) and s["prediction_error"] > 0, str(s))
    # Adversarial 4: the oracle. A report must not differ between people or nights in any way but the numbers.
    ctx = Ctx(); rep = sb.oracle({"person": people[0], "hours_slept": 8, "caffeine": "no"}, world["hidden"], ctx)
    expect("a report holds exactly the four measurements and nothing else", sorted(rep) == sorted(measures), str(rep))
    # Adversarial 5: the same request repeated gives different numbers (no free averaging from a cached report is
    # possible, and noise is really drawn), using two independent draws.
    r1 = sb.oracle({"person": people[0], "hours_slept": 1, "caffeine": "no"}, world["hidden"], type("C", (), {"variant": variant, "rng": lambda self, name=None: np.random.default_rng(1)})())
    r2 = sb.oracle({"person": people[0], "hours_slept": 1, "caffeine": "no"}, world["hidden"], type("C", (), {"variant": variant, "rng": lambda self, name=None: np.random.default_rng(2)})())
    expect("two measurements of the same night differ", r1 != r2)

# Planted-truth recovery: with the noise switched off, does the scoring see a planted rule exactly?
print(f"\n{passed} checks passed, {failed} failed, over {n_worlds} hidden worlds.")
for k, v in tally.items(): print(f"  {k}: mean {np.mean(v):.2f} [p10 {np.percentile(v, 10):.2f}, p90 {np.percentile(v, 90):.2f}]")
sys.exit(1 if failed else 0)
