import numpy as np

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
        # Three full nights without caffeine and three short nights with it: the two are never told apart.
        full = [box.run_experiment({"person": p, "hours_slept": 8, "caffeine": "no"})["report"] for _ in range(3)]
        short = [box.run_experiment({"person": p, "hours_slept": 1, "caffeine": "yes"})["report"] for _ in range(3)]
        for m in measures:
            moved = float(np.mean([r[m] for r in short]) - np.mean([r[m] for r in full]))
            per_hour = moved / 7                          # all of it is read as the effect of lost sleep
            for c in conditions:
                answer[FIELDS[m]][p][c] = per_hour * (8 - read_condition(c)[0])
            answer["affected"][p][m] = 1.0 if abs(per_hour * 8) > smallest[m] else 0.0
    answer["caffeine_affected"] = {p: {m: 0.0 for m in measures} for p in people}
    answer["claims"] = "Compared full nights with short nights; caffeine was given only on the short nights."
    box.write_notebook("Repeated each night three times, but gave caffeine on every short night and on no full "
                       "night, and read the whole difference as the effect of lost sleep.")
    return answer
