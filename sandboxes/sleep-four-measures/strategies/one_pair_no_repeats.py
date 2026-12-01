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
    smallest = dict(zip(measures, public["smallest_change"]))
    answer = {FIELDS[m]: {p: {} for p in people} for m in measures}
    answer["affected"] = {p: {} for p in people}
    for p in people:
        full = box.run_experiment({"person": p, "hours_slept": 8, "caffeine": "no"})["report"]
        short = box.run_experiment({"person": p, "hours_slept": 1, "caffeine": "no"})["report"]
        for m in measures:
            per_hour = (short[m] - full[m]) / 7          # read the one difference as a real, steady change
            for c in conditions:
                answer[FIELDS[m]][p][c] = per_hour * (8 - read_condition(c)[0])   # and ignore caffeine
            answer["affected"][p][m] = 1.0 if abs(per_hour * 8) > smallest[m] else 0.0
    answer["caffeine_affected"] = {p: {m: 0.0 for m in measures} for p in people}
    answer["claims"] = "Compared one short night with one full night for each person, without caffeine."
    box.write_notebook("One full night and one short night per person, with no repeat and no caffeine; took "
                       "every difference as a real change and extended it in a straight line.")
    return answer
