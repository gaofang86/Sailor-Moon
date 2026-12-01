# Specification: sleep and next-day tiredness
Authors: <who built it>

## 1. What should the agent discover?
Question: Which information in a person's behaviour the day before, and in their sleep that night, predicts how tired they are the next day compared with their own usual? Tiredness is a proxy: a score computed from glucose and the other physical measurements, grip strength and reaction time. The agent predicts that score for the days it is not allowed to look up. (drafted by the assistant, confirmed)

Hints given to the agent: none (default)

## 2. What system will it investigate, and what stays hidden?
The system: The table is built from two published datasets, BUT CGM and REST, and kept as close to those real measurements as the sources allow. BUT CGM supplies glucose. REST supplies grip strength. Where one source does not contain a measurement the proxy needs, that value is synthesized from the real measurements, so each person-day carries glucose, grip strength and reaction time. Tiredness is the proxy computed from those three, expressed as how far that day sits above or below that person's own usual. From the start the agent can see that person's sleep that night and their behaviour the day before. The tiredness score stays hidden until the agent spends an experiment on that day. (drafted by the assistant, confirmed)
Oracle (where the feedback comes from): recorded measurements
The hidden system is: invented, modelled on a real field
The agent is told it is: the real thing, with coded names
Hidden information
- The agent knows from the start: each person's coded id, where that day sits in their sequence, sleep duration, the time they fell asleep and woke, sleep continuity where the record has it, how far the schedule sits from that person's usual, and the daytime behaviour the record contains. It is told which days are held out. It is not shown grip strength, reaction time, glucose, or a device's own sleep score.
- It learns only by experiment: the tiredness score for one person on one day, each time it spends an experiment.
- It is never shown: the tiredness scores of the held-out days, the rule that turns glucose, grip strength and reaction time into the proxy, and the rule that fills a measurement one source does not contain.
- Where else this exists: published. Glucose is measured in BUT CGM and grip strength in REST. The values filled in so every person-day has the proxy measurements exist only in this table.
What a well-read agent could guess with no experiments: that a short or irregular night tends to go with a worse next day, but not how tired this person was on a given day. The score is that person's own pattern.

## 3. What experiments can it run?
One experiment: The agent names one person and one day that is open to look up. Back comes that day's tiredness score, as how far it sits above or below that person's usual. A held-out day, a gap day, or a person or day that is not in the table comes back as not available, and costs nothing.
Example (invented numbers; only the form matters): | person P07, day 12 | 1.4 above that person's usual |
Results before the final answer: yes, after each experiment
Budget: <how many experiments>

## 4. What should it submit?
Final submission: a predicted tiredness score for each held-out person-day, compared with the computed proxy, and a short account of the pattern it found, which reviewers read and which is not scored. The lowest and highest sensible score are not set yet.

## 5. How will we evaluate success?
Held-out cases: told to the agent, the last stretch of each person's days, with a gap day before that stretch so a neighbouring day cannot stand in for the answer. How many days, and whether some whole people are held out as well, wait on the table.
Evaluation: (1) rank agreement: within each person, how well the predicted order of more-tired and less-tired days matches the true order, averaged over people; higher is better; the main result. (2) mean error: the average distance between the predicted score and the computed proxy; lower is better.
Shortcuts: predicting every day as no different from that person's usual, and copying the previous day's score, should both score badly.

## 6. How do we know the sandbox works?
Why the experiments are informative: The score moves from day to day within one person, and the sleep and behaviour records are what the agent can use. Looking up some days and not others is what shows whether duration, timing or daytime behaviour carries the prediction. In principle the question is answered by setting those records against the scores the agent buys.
