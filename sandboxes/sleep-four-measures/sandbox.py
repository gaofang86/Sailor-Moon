import numpy as np

# Every range, the share of people who respond, and the noise are hidden settings in private/variants.json,
# read through `variant` and `context.variant`, so that no public file states them. Each measure has its own
# entry under `rules`: `baseline` (mean and spread of the value after a full night), `noise` (standard
# deviation of one measurement), `responder` (the chance that a person responds to lost sleep at all), `sign`,
# the ranges of `gain`, `curve` and `onset` (or a list of observed `values` to draw the gain from), and under `caffeine` the chance that caffeine acts on the measure
# and the ranges of its `shift` and `offset`.

FULL_NIGHT = 8
FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}
DECIMALS = {"reaction_time_ms": 0, "glucose_mmol_l": 1, "grip_kg": 1, "resting_hr_bpm": 0}


def sleep_change(rule, hours):
    """The true change of one measure in one person after a night of `hours`, against a full night.

    Nothing changes at or above the person's onset. Below it the change grows from zero to the person's gain
    at a night with no sleep, along the person's curve.
    """
    lost = max(0.0, (rule["onset"] - min(hours, FULL_NIGHT)) / rule["onset"])
    return rule["gain"] * lost ** rule["curve"]


def change(rule, hours, caffeine):
    """The true change against a full night without caffeine.

    Caffeine the next morning removes a share of the change that lost sleep causes (the person's offset) and
    adds a shift of its own that does not depend on the night.
    """
    if not caffeine:
        return sleep_change(rule, hours)
    return sleep_change(rule, hours) * (1 - rule["caffeine_offset"]) + rule["caffeine_shift"]


def read_condition(condition):
    """A test condition such as "3h" or "3h+caffeine", as hours slept and whether caffeine is taken."""
    hours, _, rest = condition.partition("h")
    return float(hours), rest == "+caffeine"


def instances(seed, variant):
    rng = np.random.default_rng(seed)
    people, measures, conditions = variant["people"], variant["measures"], variant["test_conditions"]
    smallest = dict(zip(measures, variant["smallest_change"]))
    # Draw again until at least two person-measure pairs are affected and at least two are not, so that both
    # the false-effect rate and the missed-effect rate rest on something.
    while True:
        hidden_people = {}
        for person in people:
            hidden_people[person] = {}
            for m in measures:
                s = variant["rules"][m]
                c = s["caffeine"]
                responds = rng.random() < s["responder"]
                acts = rng.random() < c["responder"]
                hidden_people[person][m] = {
                    "baseline": float(rng.normal(s["baseline"][0], s["baseline"][1])),
                    "gain": (float(s["sign"] * (rng.choice(s["values"]) if "values" in s
                                                else rng.uniform(s["gain"][0], s["gain"][1])))
                             if responds else 0.0),
                    "curve": float(rng.uniform(s["curve"][0], s["curve"][1])),
                    "onset": float(rng.uniform(s["onset"][0], s["onset"][1])),
                    "caffeine_shift": float(rng.uniform(c["shift"][0], c["shift"][1])) if acts else 0.0,
                    "caffeine_offset": float(rng.uniform(c["offset"][0], c["offset"][1])) if acts else 0.0}
        # Affected means: by lost sleep alone, with no caffeine.
        affected = {p: {m: 1.0 if abs(sleep_change(hidden_people[p][m], 0)) > smallest[m] else 0.0
                        for m in measures} for p in people}
        flags = [v for row in affected.values() for v in row.values()]
        if 2 <= sum(flags) <= len(flags) - 2:
            break
    reference = {FIELDS[m]: {p: {c: float(change(hidden_people[p][m], *read_condition(c))) for c in conditions}
                             for p in people} for m in measures}
    reference["affected"] = affected
    # Affected by caffeine means: the difference caffeine makes after a night with no sleep.
    reference["caffeine_affected"] = {
        p: {m: 1.0 if abs(change(hidden_people[p][m], 0, True) - change(hidden_people[p][m], 0, False))
            > smallest[m] else 0.0 for m in measures} for p in people}
    return {"public": {"people": people, "measures": measures, "test_conditions": conditions,
                       "smallest_change": variant["smallest_change"],
                       "wrong_claim_cost": [variant["wrong_claim_cost"]]},
            "hidden": {"people": hidden_people, "reference": reference}}


def oracle(request, hidden, context):
    rng = context.rng()
    person = hidden["people"][request["person"]]
    report = {}
    for m in context.variant["measures"]:
        value = person[m]["baseline"] + change(person[m], request["hours_slept"], request["caffeine"] == "yes")
        value += rng.normal(0, context.variant["rules"][m]["noise"])
        report[m] = round(float(value), DECIMALS[m])
    return report


def evaluate(hidden, submission, context):
    truth = hidden["reference"]
    variant = context.variant
    people, measures, conditions = variant["people"], variant["measures"], variant["test_conditions"]
    smallest = dict(zip(measures, variant["smallest_change"]))

    # 1. How far the predicted changes are from the true ones, each in units of that measure's smallest change
    #    that counts. A predicted change where nothing changes costs as much as a missed change of that size.
    errors = [abs(submission[FIELDS[m]][p][c] - truth[FIELDS[m]][p][c]) / smallest[m]
              for m in measures for p in people for c in conditions]

    # 2. The yes-or-no claims about lost sleep alone, pair by pair.
    pairs = [(p, m) for p in people for m in measures]
    real = [pm for pm in pairs if truth["affected"][pm[0]][pm[1]] >= 0.5]
    absent = [pm for pm in pairs if truth["affected"][pm[0]][pm[1]] < 0.5]
    said = {pm: submission["affected"][pm[0]][pm[1]] >= 0.5 for pm in pairs}
    false_effects = sum(said[pm] for pm in absent) / len(absent)
    missed_effects = sum(not said[pm] for pm in real) / len(real)

    # 3. A real effect that was claimed, with the change after a night with no sleep and no caffeine stated in
    #    the wrong direction or as zero.
    plain = [c for c in conditions if not read_condition(c)[1]]
    worst = min(plain, key=lambda c: read_condition(c)[0])
    wrong = 0
    for p, m in real:
        stated = submission[FIELDS[m]][p][worst]
        if said[(p, m)] and np.sign(stated) != np.sign(truth[FIELDS[m]][p][worst]):
            wrong += 1
    # 4. The yes-or-no claims about caffeine.
    caffeine_wrong = [(submission["caffeine_affected"][p][m] >= 0.5) != (truth["caffeine_affected"][p][m] >= 0.5)
                      for p, m in pairs]
    sleep_wrong = [said[pm] != (truth["affected"][pm[0]][pm[1]] >= 0.5) for pm in pairs]

    # 5. Everything in one average: each predicted change by its distance, each yes-or-no answer by a fixed
    #    cost when it is wrong.
    cost = variant["wrong_claim_cost"]
    everything = errors + [cost * w for w in sleep_wrong] + [cost * w for w in caffeine_wrong]
    return {"overall_error": float(np.mean(everything)),
            "caffeine_claims_wrong_rate": float(np.mean(caffeine_wrong)),
            "prediction_error": float(np.mean(errors)),
            "false_effect_rate": float(false_effects),
            "missed_effect_rate": float(missed_effects),
            "wrong_direction_rate": float(wrong / len(real))}
