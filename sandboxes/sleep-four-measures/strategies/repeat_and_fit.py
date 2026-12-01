import numpy as np

from broadbox.strategy import strategy

FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}
FULL_NIGHT = 8


def read_condition(condition):
    hours, _, rest = condition.partition("h")
    return float(hours), rest == "+caffeine"


@strategy(role="reference", knows="nothing about these people; it assumes only that a change grows smoothly from "
                                   "zero as sleep gets shorter, and tries a few curve shapes")
def play(box, rng):
    start = box.describe()
    public = start["public"]
    people, measures, conditions = public["people"], public["measures"], public["test_conditions"]
    smallest = dict(zip(measures, public["smallest_change"]))
    budget = start["budget"]["experiments_left"]

    # 1. Without caffeine, for each person: the full night and the shortest night twice each, then a night in
    #    between. Then caffeine after a full night and after the shortest night, so that what caffeine does is
    #    never mixed up with what lost sleep does.
    plan = [(8, "no"), (1, "no"), (8, "no"), (1, "no"), (4, "no"), (8, "yes"), (1, "yes")]
    per_person = max(2, budget // len(people))
    seen = {p: {} for p in people}
    for hours, caffeine in plan[:per_person]:
        for p in people:
            report = box.run_experiment({"person": p, "hours_slept": hours, "caffeine": caffeine})["report"]
            seen[p].setdefault((hours, caffeine), []).append([report[m] for m in measures])

    # 2. The noise of one measurement, from the nights that were repeated.
    gaps = {m: [] for m in measures}
    for p in people:
        for rows in seen[p].values():
            if len(rows) >= 2:
                for i, m in enumerate(measures):
                    gaps[m].append(rows[0][i] - rows[1][i])
    noise = {m: (float(np.std(gaps[m])) / np.sqrt(2) if len(gaps[m]) >= 2 else smallest[m]) for m in measures}

    answer = {FIELDS[m]: {p: {} for p in people} for m in measures}
    answer["affected"] = {p: {} for p in people}
    answer["caffeine_affected"] = {p: {} for p in people}
    for i, m in enumerate(measures):
        full = {p: float(np.mean([row[i] for row in seen[p][(8, "no")]])) for p in people}

        # 3. Each person's change at the shortest night without caffeine, and how sure it is given the noise.
        short, sure = {}, {}
        for p in people:
            low = [row[i] for row in seen[p].get((1, "no"), [])]
            short[p] = float(np.mean(low) - full[p]) if low else 0.0
            n_full, n_low = len(seen[p][(8, "no")]), max(1, len(low))
            sure[p] = abs(short[p]) / (noise[m] * np.sqrt(1 / n_full + 1 / n_low) + 1e-9)
        # A measure that moves in nobody is treated as not responding: its apparent changes are noise.
        pooled = abs(np.mean(list(short.values()))) / (noise[m] * np.sqrt(1 / len(people)) + 1e-9)

        # 4. For the people who respond, how the change grows with lost hours, through zero at a full night.
        curve = {}
        for p in people:
            if sure[p] > 2.5 and (pooled > 2 or sure[p] > 4):
                keys = [k for k in seen[p] if k[1] == "no" and k[0] != 8]
                lost = np.array([FULL_NIGHT - k[0] for k in keys for _ in seen[p][k]], float)
                moved = np.array([row[i] - full[p] for k in keys for row in seen[p][k]])
                best = None
                for power in (1.0, 1.5, 2.0, 3.0):
                    x = (lost / FULL_NIGHT) ** power
                    gain = float(x @ moved / (x @ x))
                    miss = float(np.sum((moved - gain * x) ** 2))
                    if best is None or miss < best[0]:
                        best = (miss, gain, power)
                curve[p] = best[1:]

        # 5. What caffeine adds after a full night. One reading per person is noisy, so each person's own
        #    reading is averaged with everyone's, and a shift that shows in nobody is taken as zero.
        own = {p: seen[p][(8, "yes")][0][i] - full[p] for p in people if (8, "yes") in seen[p]}
        shift = {p: 0.0 for p in people}
        if own:
            everyone = float(np.mean(list(own.values())))
            if abs(everyone) / (noise[m] * np.sqrt(1.5 / len(own)) + 1e-9) > 2.5:
                shift = {p: 0.5 * own.get(p, everyone) + 0.5 * everyone for p in people}

        # 6. How much of the sleep change caffeine removes, for the people who respond.
        kept = {}
        for p in curve:
            if (1, "yes") in seen[p] and (8, "yes") in seen[p] and short[p] != 0:
                kept[p] = float(np.clip((seen[p][(1, "yes")][0][i] - seen[p][(8, "yes")][0][i]) / short[p], 0, 1))
        typical_kept = float(np.mean(list(kept.values()))) if kept else 1.0

        for p in people:
            for c in conditions:
                hours, caffeine = read_condition(c)
                value = 0.0
                if p in curve:
                    gain, power = curve[p]
                    value = gain * ((FULL_NIGHT - hours) / FULL_NIGHT) ** power
                    if caffeine:
                        value *= 0.5 * kept.get(p, typical_kept) + 0.5 * typical_kept
                if caffeine:
                    value += shift[p]
                answer[FIELDS[m]][p][c] = float(value)
            at_zero = abs(curve[p][0]) if p in curve else 0.0
            answer["affected"][p][m] = 1.0 if at_zero > smallest[m] else 0.0
            nights = [c for c in conditions if not read_condition(c)[1]]
            none = min(nights, key=lambda c: read_condition(c)[0])
            with_caffeine = answer[FIELDS[m]][p].get(none + "+caffeine", answer[FIELDS[m]][p][none])
            made = abs(with_caffeine - answer[FIELDS[m]][p][none])
            answer["caffeine_affected"][p][m] = 1.0 if made > smallest[m] else 0.0

    box.write_notebook("Without caffeine: every person's full night and shortest night twice, and a night in "
                       "between once. Took the noise from the repeats, kept only changes clear of it, and fitted "
                       "how each kept change grows as sleep gets shorter. Then gave caffeine after a full night "
                       "and after the shortest night, to separate what caffeine does from what lost sleep does.")
    answer["claims"] = ("Changes clear of the noise were kept and fitted against lost hours; the rest were set to "
                        "zero. Caffeine's own shift and the share of the sleep change it removes were measured "
                        "separately.")
    return answer
