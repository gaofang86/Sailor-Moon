import numpy as np

from broadbox.strategy import strategy

FIELDS = {"reaction_time_ms": "reaction_time_change", "glucose_mmol_l": "glucose_change",
          "grip_kg": "grip_change", "resting_hr_bpm": "resting_hr_change"}
FULL_NIGHT = 8


@strategy(role="reference", knows="nothing beyond the task description")
def play(box, rng):
    start = box.describe()
    public = start["public"]
    people, measures, nights = public["people"], public["measures"], public["test_nights"]
    smallest = dict(zip(measures, public["smallest_change"]))
    budget = start["budget"]["experiments_left"]

    # 1. For each person: the full night and the shortest night twice each, then a night in between.
    plan = [8, 1, 8, 1, 4, 6]
    per_person = max(2, budget // len(people))
    seen = {p: {} for p in people}
    for hours in plan[:per_person]:
        for p in people:
            report = box.run_experiment({"person": p, "hours_slept": hours})["report"]
            seen[p].setdefault(hours, []).append([report[m] for m in measures])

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
    for i, m in enumerate(measures):
        # 3. Each person's change at the shortest night, and how sure it is given the noise.
        short, sure = {}, {}
        for p in people:
            full = np.mean([row[i] for row in seen[p][8]])
            low = [row[i] for row in seen[p].get(1, [])]
            short[p] = float(np.mean(low) - full) if low else 0.0
            n_full, n_low = len(seen[p][8]), max(1, len(low))
            sure[p] = abs(short[p]) / (noise[m] * np.sqrt(1 / n_full + 1 / n_low) + 1e-9)
        # A measure that moves in nobody is treated as not responding: its apparent changes are noise.
        pooled = abs(np.mean(list(short.values()))) / (noise[m] * np.sqrt(1 / len(people)) + 1e-9)
        for p in people:
            responds = sure[p] > 2.5 and (pooled > 2 or sure[p] > 4)
            if responds:
                # 4. Fit how the change grows with lost hours, through zero at a full night.
                full = np.mean([row[i] for row in seen[p][8]])
                lost = np.array([FULL_NIGHT - h for h, rows in seen[p].items() if h != 8 for _ in rows], float)
                moved = np.array([row[i] - full for h, rows in seen[p].items() if h != 8 for row in rows])
                best = None
                for power in (1.0, 1.5, 2.0, 3.0):
                    x = (lost / FULL_NIGHT) ** power
                    gain = float(x @ moved / (x @ x))
                    miss = float(np.sum((moved - gain * x) ** 2))
                    if best is None or miss < best[0]:
                        best = (miss, gain, power)
                _, gain, power = best
                for h in nights:
                    answer[FIELDS[m]][p][str(h)] = float(gain * ((FULL_NIGHT - h) / FULL_NIGHT) ** power)
            else:
                for h in nights:
                    answer[FIELDS[m]][p][str(h)] = 0.0
            at_zero = abs(answer[FIELDS[m]][p][str(min(nights))])
            answer["affected"][p][m] = 1.0 if responds and at_zero > smallest[m] else 0.0

    box.write_notebook("Gave every person the full night and the shortest night twice, and the nights in between "
                       "once. Took the noise from the repeats, kept only changes clear of it, and fitted how each "
                       "kept change grows as sleep gets shorter.")
    answer["claims"] = "Changes clear of the noise were kept and fitted against lost hours; the rest were set to zero."
    return answer
