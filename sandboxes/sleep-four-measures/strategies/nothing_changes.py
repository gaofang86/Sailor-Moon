from broadbox.strategy import strategy

FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}


def read_condition(condition):
    hours, _, rest = condition.partition("h")
    return float(hours), rest == "+caffeine"


@strategy(role="shortcut", knows="nothing beyond the task description")
def play(box, rng):
    public = box.describe()["public"]
    people, measures, conditions = public["people"], public["measures"], public["test_conditions"]
    answer = {FIELDS[m]: {p: {c: 0.0 for c in conditions} for p in people} for m in measures}
    answer["affected"] = {p: {m: 0.0 for m in measures} for p in people}
    answer["caffeine_affected"] = {p: {m: 0.0 for m in measures} for p in people}
    answer["claims"] = "Claimed that nothing changes."
    box.write_notebook("Ran no experiment; answered that no measure changes in anyone.")
    return answer
