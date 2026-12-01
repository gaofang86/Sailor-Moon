from broadbox.strategy import strategy

FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}
# A commonly reported slowing of median reaction time after a night with no sleep, in milliseconds.
TYPICAL_SLOWING = 41.0


@strategy(role="shortcut", knows="that total sleep loss typically slows reaction time by about 40 ms, and a guess "
                                 "that the other three measures do not move; nothing about these people")
def play(box, rng):
    public = box.describe()["public"]
    people, measures, nights = public["people"], public["measures"], public["test_nights"]
    answer = {FIELDS[m]: {p: {str(h): 0.0 for h in nights} for p in people} for m in measures}
    for p in people:
        for h in nights:
            answer[FIELDS["reaction_time_ms"]][p][str(h)] = TYPICAL_SLOWING * (8 - h) / 8
    answer["affected"] = {p: {m: 1.0 if m == "reaction_time_ms" else 0.0 for m in measures} for p in people}
    answer["claims"] = "Answered from a typical slowing of reaction time, with no experiment."
    box.write_notebook("Ran no experiment; gave everyone the same typical slowing and no other change.")
    return answer
