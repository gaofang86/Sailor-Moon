# Specification: next-day reported tiredness
Authors: Bakdaulet-omeraiuly

## 1. What should the agent discover?
Question: Can the preceding calendar day's recorded sleep and activity predict whether a participant reports tiredness on the next calendar day, beyond that participant's usual reporting level? The outcome is a subjective self-report, not a grip/reaction/glucose composite. (assistant draft; creator confirmation pending)
Hints given to the agent: none

## 2. What system will it investigate, and what stays hidden?
The system: Recorded participant-day observations from LifeSnaps v4. A positive label means at least one TIRED mood endorsement that day. A negative means mood responses were recorded but none endorsed tiredness. No-mood days are excluded. At least twenty eligible paired days are required per participant, within the study collection windows. The fixed split contains 1174 queryable days, 317 held-out days and 29 excluded gap observations. This tests whether limited queries and daily records carry predictive information beyond a reporting tendency. Mood is self-reported and max-pooled over the day; reporting frequency and missing mood days create selection effects. Device sleep estimates and observational confounding limit interpretation; no clinical validity or causal effect is claimed. Sleep and activity features are from exactly one calendar day earlier.
Oracle (where the feedback comes from): recorded measurements
The hidden system is: a real physical system
The agent is told it is: the real thing, with coded names
Hidden information
- The agent knows from the start: coded participants, calendar-day positions, missingness, previous-day sleep and activity features, which days can be queried, and which days must be predicted.
- It learns only by experiment: whether tiredness was endorsed on one queryable day.
- It is never shown: outcomes of held-out or gap days, raw identifiers, or the participant code key.
- Where else this exists: published
What a well-read agent could guess with no experiments: a plausible association between sleep and tiredness, but not this participant's recorded daily response.

## 3. What experiments can it run?
One experiment: Name one coded participant and calendar-day position. Receive the recorded binary tiredness endorsement. Held-out, gap, absent and malformed requests are refused without charge. Repeating a successful request returns the same report without charge.
Example (invented numbers; only the form matters): | person P002, day 1 | outcome [0.37], a fictional numeric format example, not an observed binary label |
Results before the final answer: yes, after each experiment
Budget: 379

## 4. What should it submit?
Final submission: A probability from zero to one for each held-out case, plus a short explanation read by reviewers and not scored.

## 5. How will we evaluate success?
Held-out cases: told to the agent, the last fifth of available paired observations per person, rounded up and at least four, with at least one calendar gap day before the first held-out date. These are within-person future observations, not an unseen-person test.
Evaluation: Main result: Spearman rank agreement within each person, averaged equally over people with both outcome classes; higher is better. Supporting results: Brier squared probability error, lower is better; threshold accuracy and balanced accuracy at one half, higher is better. Constant predictions get zero rank agreement for otherwise comparable participants. Differences no greater than a trillionth count as numerical ties. (assistant draft; creator confirmation pending)
Shortcuts: Predict a participant's mean purchased outcome or copy the latest purchased day. These are comparisons, not presumed failures; their actual performance must be reported. (assistant draft; creator confirmation pending)

## 6. How do we know the sandbox works?
Why the experiments are informative: Purchased outcomes can estimate reporting tendencies and associations with publicly available preceding-day features. Fixed strategies fit only purchased labels. Current comparisons are evidence about informativeness, including weak or negative results, and do not assume sleep predicts tiredness well. (assistant draft; creator confirmation pending)
