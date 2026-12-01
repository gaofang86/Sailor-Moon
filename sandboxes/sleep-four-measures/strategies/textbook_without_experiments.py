from broadbox.strategy import strategy

FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}


def read_condition(condition):
    hours, _, rest = condition.partition("h")
    return float(hours), rest == "+caffeine"

# What a textbook leads one to expect after a night with no sleep, and from caffeine.
TEXTBOOK = {"reaction_time_ms": 40.0, "glucose_mmol_l": 0.5, "grip_kg": -2.0, "resting_hr_bpm": 4.0}
CAFFEINE_SHIFT = {"reaction_time_ms": 0.0, "glucose_mmol_l": 0.0, "grip_kg": 0.0, "resting_hr_bpm": 3.0}
CAFFEINE_KEEPS = {"reaction_time_ms": 0.5, "glucose_mmol_l": 1.0, "grip_kg": 1.0, "resting_hr_bpm": 1.0}


@strategy(role="shortcut", knows="general expectations about lost sleep and caffeine, and nothing about these people")
def play(box, rng):
    public = box.describe()["public"]
    people, measures, conditions = public["people"], public["measures"], public["test_conditions"]
    answer = {FIELDS[m]: {p: {} for p in people} for m in measures}
    for m in measures:
        for p in people:
            for c in conditions:
                hours, caffeine = read_condition(c)
                value = TEXTBOOK[m] * (8 - hours) / 8
                if caffeine:
                    value = value * CAFFEINE_KEEPS[m] + CAFFEINE_SHIFT[m]
                answer[FIELDS[m]][p][c] = value
    answer["affected"] = {p: {m: 1.0 for m in measures} for p in people}
    answer["caffeine_affected"] = {p: {m: 1.0 if m in ("reaction_time_ms", "resting_hr_bpm") else 0.0
                                       for m in measures} for p in people}
    answer["claims"] = "Answered from general expectations, with no experiment."
    box.write_notebook("Ran no experiment; gave every person the same expected change for every measure.")
    return answer
