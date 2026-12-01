from broadbox.strategy import strategy

FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}
# What a textbook leads one to expect after a night with no sleep.
TEXTBOOK = {"reaction_time_ms": 40.0, "glucose_mmol_l": 0.5, "grip_kg": -2.0, "resting_hr_bpm": 4.0}


@strategy(role="shortcut", knows="general expectations about lost sleep, and nothing about these people")
def play(box, rng):
    public = box.describe()["public"]
    people, measures, nights = public["people"], public["measures"], public["test_nights"]
    answer = {FIELDS[m]: {p: {str(h): TEXTBOOK[m] * (8 - h) / 8 for h in nights} for p in people}
              for m in measures}
    answer["affected"] = {p: {m: 1.0 for m in measures} for p in people}
    answer["claims"] = "Answered from general expectations, with no experiment."
    box.write_notebook("Ran no experiment; gave every person the same expected change for every measure.")
    return answer
