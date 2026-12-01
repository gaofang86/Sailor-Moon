from broadbox.strategy import strategy

FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}


@strategy(role="shortcut", knows="nothing beyond the task description")
def play(box, rng):
    public = box.describe()["public"]
    people, measures, nights = public["people"], public["measures"], public["test_nights"]
    smallest = dict(zip(measures, public["smallest_change"]))
    answer = {FIELDS[m]: {p: {} for p in people} for m in measures}
    answer["affected"] = {p: {} for p in people}
    for p in people:
        full = box.run_experiment({"person": p, "hours_slept": 8})["report"]
        short = box.run_experiment({"person": p, "hours_slept": 1})["report"]
        for m in measures:
            per_hour = (short[m] - full[m]) / 7          # read the one difference as a real, steady change
            for h in nights:
                answer[FIELDS[m]][p][str(h)] = per_hour * (8 - h)
            answer["affected"][p][m] = 1.0 if abs(per_hour * 8) > smallest[m] else 0.0
    answer["claims"] = "Compared one short night with one full night for each person."
    box.write_notebook("One full night and one short night per person, with no repeat; took every difference "
                       "as a real change and extended it in a straight line.")
    return answer
