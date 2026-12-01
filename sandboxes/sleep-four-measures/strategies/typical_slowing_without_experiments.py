from broadbox.strategy import strategy

FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}


def read_condition(condition):
    hours, _, rest = condition.partition("h")
    return float(hours), rest == "+caffeine"

# A commonly reported slowing of median reaction time after a night with no sleep, in milliseconds, and common
# expectations of caffeine: it halves that slowing and does not move resting heart rate.
TYPICAL_SLOWING = 41.0
CAFFEINE_KEEPS = 0.5
CAFFEINE_HEART_RATE = 0.0


@strategy(role="shortcut", knows="that total sleep loss typically slows reaction time by about 40 ms, that caffeine "
                                 "counters part of it and leaves heart rate alone, and a guess that nothing "
                                 "else moves; nothing about these people")
def play(box, rng):
    public = box.describe()["public"]
    people, measures, conditions = public["people"], public["measures"], public["test_conditions"]
    answer = {FIELDS[m]: {p: {c: 0.0 for c in conditions} for p in people} for m in measures}
    for p in people:
        for c in conditions:
            hours, caffeine = read_condition(c)
            slowing = TYPICAL_SLOWING * (8 - hours) / 8
            answer[FIELDS["reaction_time_ms"]][p][c] = slowing * (CAFFEINE_KEEPS if caffeine else 1.0)
            answer[FIELDS["resting_hr_bpm"]][p][c] = CAFFEINE_HEART_RATE if caffeine else 0.0
    answer["affected"] = {p: {m: 1.0 if m == "reaction_time_ms" else 0.0 for m in measures} for p in people}
    answer["caffeine_affected"] = {p: {m: 1.0 if m == "reaction_time_ms" else 0.0 for m in measures}
                                   for p in people}
    answer["claims"] = "Answered from typical effects of lost sleep and caffeine, with no experiment."
    box.write_notebook("Ran no experiment; gave everyone the same typical effects.")
    return answer
