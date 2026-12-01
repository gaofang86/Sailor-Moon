# Project framework: can daily records predict next-day physical state?

Status: draft, 2026-12-01. The framework below was written before any data was downloaded. Everything marked
"to verify" comes from the datasets' description pages and has not been checked against the actual files.

## Update, 2026-12-01 3 PM: first look at the BUT CGM data

The small tables of BUT CGM (PhysioNet, version 1.0.0, CC BY 4.0) have since been downloaded and summarized.
REST and PMData have not been downloaded. Scores below are rank agreement within each person on people the
rule never saw, where 0 is guessing and 1 is perfect.

- Usable data: 57 people, 553 night-to-next-day pairs, 2,872 meals. Sleep is one record per night with
  bedtime, wake time and duration only. There are no night wakings, no sleep stages, no grip strength and no
  reaction time in this dataset.
- Sleep does not predict next-day glucose here. Duration alone scores about -0.06 to +0.06 across six glucose
  outcomes (daily mean, variability, time above 7.8 mmol/L, peak, waking glucose, overnight glucose). Adding
  bedtime, wake time and the previous day's food and exercise does not help.
- Sleep does not predict next-day calories, sugar or exercise time either (about 0.05).
- What sleep does predict is self-rated sleep quality (0.31), the time of the first meal (0.31) and steps
  (0.15). The last two follow from waking later.
- The previous day's activity and eating barely predict that night's sleep. The strongest link is a later last
  meal with a later bedtime (0.14).
- For comparison, the glucose rise after a single meal is predictable: carbohydrate alone 0.31, and 0.50 with
  the glucose level before the meal. Last night's sleep adds nothing to that.

Consequence for this framework: with BUT CGM, a task of the form "sleep predicts next-day glucose" has a best
answer no better than "same as usual", so it cannot separate stronger agents from weaker ones. These numbers
describe young, healthy, active adults with simple sleep records. They do not show that sleep has no effect
on glucose.

## 1. Goal

Build a science task for AI agents (a BroadBox sandbox). The agent may make only a limited number of queries
and has to work out which information in a person's daily records predicts their physical state the next day.

The task tests whether the agent chooses well what to look up and can find a pattern in what it sees. It does
not test how much it has memorized.

## 2. Question structure

**Main question**

> Which information in a person's behaviour the day before and their sleep record that night predicts whether
> their physical state the next day is better or worse than their own usual?

Three qualifiers:

- "Information in the record": the question is about predictive power only. It makes no causal claim, and no
  claim that a device's record equals true sleep.
- "Physical state": a measured, objective outcome, not a self-rating.
- "Than their own usual": differences between people are set aside. Only day-to-day change within one person
  counts.

**Four layers of sub-questions**

| Layer | Sub-question | What it tests |
|---|---|---|
| 1 | How much can sleep duration alone predict? | Whether the plainest common sense works; also the reference for the later layers |
| 2 | At similar durations, how much more do other sleep features explain (bedtime, continuity, regularity)? | Whether there is information beyond duration |
| 3 | Beyond sleep, how much more does daytime behaviour explain? | Whether behaviour acts only through sleep or has its own effect |
| 4 | Are these patterns shared by everyone, or do they differ by person? | Whether a pattern transfers from some people to others |

Each layer asks how much more is explained on top of the layer before, so the layers are ordered and
comparable.

"Behaviour" in layer 3 is not fixed to screen time. Whatever the data records is used: screen time, caffeine,
alcohol, exercise load.

## 3. Input

What the agent can see from the start. One row is one person on one day.

| Category | Content | Required? |
|---|---|---|
| Identity | A coded person ID (no real names) and the day's position in that person's sequence | Required |
| Sleep duration | Total sleep that night | Required |
| Sleep timing | Time fell asleep, time woke | Needed for layer 2 |
| Sleep continuity | Number or duration of night wakings, sleep efficiency | Needed for layer 2 |
| Sleep regularity | Deviation from the person's usual schedule (derived from the items above) | Needed for layer 2 |
| Daytime behaviour | Screen time, caffeine, alcohol, exercise load, whichever exist | Needed for layer 3 |
| Context flags | Match day, travel day, weekday or weekend, if the data has them | Optional |

Still open: whether to give the agent any composite "sleep score" computed by the device maker. It is
computed, not measured. If provided, the agent may lean on it directly; leaving it out is cleaner.

## 4. Output

What the agent hands in at the end:

| Content | Form | Use |
|---|---|---|
| A prediction for each held-out person-day | One number: how far above or below the person's own average | Scored |
| The patterns found | A few sentences: what was useful, what was not, whether it differs by person | Read by reviewers, not scored |

## 5. Outcome measure

The hidden true result that answers are compared with.

**Requirements**

- Measured, not self-rated, and not a composite score computed by a device.
- Varies noticeably from day to day within one person. An outcome that barely changes leaves nothing to predict.
- Measured the next day, after that night's sleep.

**Candidates**

| Outcome | Found in | Strength | Risk |
|---|---|---|---|
| Next-day resting heart rate | Data on ordinary adults | Measured directly by the device; widely used to gauge recovery | Changes little day to day, so "copy the day before" can come close |
| Next-day grip strength | Data on athletes | A measured physical performance | Day-to-day variation may be very small; measurement protocol to verify |
| Next-day activity | Both datasets | Objective | Driven mostly by schedule; the effect of sleep may be very small |

**How it is expressed**

Not as a raw value, but as how far above or below the person's own average. Differences between people are far
larger than one person's day-to-day change. With raw values an agent could score well just by recognizing who
the person is, without understanding what sleep and behaviour do.

## 6. Experiments

| Item | Content |
|---|---|
| One experiment | Name one person-day and receive that day's true outcome |
| Budget | About a third of the queryable part; the exact number depends on the row count after cleaning |
| Held out | Some days of each person, which can only be predicted |
| Leak protection | Held-out days do not sit next to queryable days, because adjacent days tend to have similar outcomes |

Decisions the agent has to make: concentrate on a few people or sample everyone; query days with extreme sleep
or ordinary days; what to query first, and what to query next given what came back. The quality of these
choices is what the task measures.

## 7. Scoring

| Score | Meaning | Direction |
|---|---|---|
| Main: rank agreement | Within each person, how well the predicted order of better and worse days matches the true order, averaged over people | Higher is better |
| Secondary: mean error | The average distance between predicted and true values | Lower is better |

**Reference lines**

| Reference line | Approach | Note |
|---|---|---|
| Guessing | Uses no information | The bar to beat |
| "Same as usual" everywhere | Predicts zero for every day | Should score badly |
| Copy the day before | Uses the previous day's outcome as today's prediction | Should score badly |
| Layer 1 | Sleep duration only | |
| Layer 2 | Adds the other sleep features | The gain over layer 1 is the information beyond duration |
| Layer 3 | Adds daytime behaviour | The gain over layer 2 is the extra information in behaviour |
| Layer 4 | A separate pattern for each person | The gain over layer 3 shows the patterns differ by person |

The reference line an agent's score exceeds shows which layer it reached.

## 8. Tests

| Test | Question it answers | How the result is used |
|---|---|---|
| The competition's automatic check | Does it run; do answers leak into anything the agent can see; are formats correct | A hard failure must be fixed |
| Scores of guessing and the shortcuts | Where the bar is; whether the shortcuts really fail | If a shortcut scores well, change the outcome or the hold-out |
| Scores of the four layer reference lines | Whether each layer carries real information in this data | Decides how many layers the task can support |
| A simple program with no AI that queries and fits carefully | Whether careful work clearly beats guessing | If not, the experiments are uninformative: change the budget or the task |
| An AI answering with no experiments | How far prior knowledge alone gets | A high score means the task is not testing learning from experiments |
| Review by a second AI that did not build the task | Whether there are flaws the builders cannot see | Technical defects are fixed; scientific limitations are recorded |
| Recomputing under several hold-outs | How much of a score is luck | Report a range, not a single number |
| Optional: a real AI trial run | Where it gets stuck; whether it finds an unexpected shortcut | Used to improve the task text |

## 9. Data split: queryable, held out, and used to validate the design

**Three parts**

| Part | Agent sees the input? | Agent can query the outcome? | Counts toward the score? | Purpose |
|---|---|---|---|---|
| Queryable part | Yes | Yes, within the budget | No | The agent experiments and finds patterns |
| Gap days | Yes | No | No | Separate the queryable part from the test set, so neighbours cannot give answers away |
| Held-out test set | Yes | No | Yes | Scoring |

The agent is told from the start which cases are held out. It knows what to predict but cannot look it up.

**Two held-out test sets**

| Test set | How it is held out | Question it answers | Layers |
|---|---|---|---|
| Unseen days | The last continuous stretch of each person's days, preceded by one gap day | Having learned about a person, can the agent predict that person's later state | 1 to 3 |
| Unseen people | All days of a few people | How much predictive power survives on a complete stranger | 4 |

The last stretch is used rather than random days for two reasons. It is closer to real use, which is predicting
the future from the past. And a block needs only one gap, whereas random days need a gap on both sides of every
held-out day, which wastes too much when data is scarce.

Starting proportions are about a quarter of each person's days, plus about a fifth of the people. The final
numbers wait for the row count after cleaning. The second test set needs additional scoring code; if time is
short, the first version uses only the first set.

**Validating the design without touching the test set**

The builders can see all the data. The real risk is adjusting the outcome, the budget and the gap until the
scores look good, leaving a task that only holds for one particular split.

| Practice | Purpose |
|---|---|
| Compare outcomes, budgets and gaps across many random splits, never on the final one | The design does not cater to one split |
| Once the final split is fixed, stop changing the design | The test set is used once |
| Every reference-line program computes only from the outcomes it queried itself, under the agent's conditions | Reference lines get no advantage |
| Report each score with its range across splits | The share that is luck is visible |

## 10. Leakage tests

"Leakage" means the agent can reach the answers, or get close, without understanding the pattern. Each row
below is a test that is actually run, not an assurance.

| Leak route | How it happens | Test | Pass criterion |
|---|---|---|---|
| Answers in a file the agent can read | True values end up in instructions, examples or code by accident | The competition's check scans for this | No hits |
| The outcome hidden in the input | One input column is nearly the outcome itself. The most dangerous case: the outcome is next-day resting heart rate and the input includes heart rate during that night's sleep | Check each input column against the outcome; predict from that column alone | No single column gets near a perfect score; if one does, remove it or state it plainly in the task |
| "Own average" computed with held-out days | If held-out days enter the average, the queried days can be used to back out the held-out ones | Compute the average from queryable days only; attempt the back-out attack once | The attack does not score well |
| Any normalization computed with held-out days | The same, in how inputs are rescaled | Use queryable days only for every conversion | Held-out inputs are unchanged after recomputing |
| Adjacent days | Today resembles yesterday, so querying a neighbour is as good as querying the answer | Run the shortcut "copy the nearest queried day" | Scores no higher than the bar |
| Row order or IDs | Rows were sorted by outcome, or IDs carry information | Shuffle the order and rerun; check IDs against outcomes | Scores unchanged; IDs have no predictive power |
| Duplicate or near-duplicate rows | The same person-day appears twice, once queryable and once held out | Find row pairs with identical or nearly identical inputs | No pair straddles the queryable and held-out sides |
| Information in a refusal | The agent requests a held-out day and the way it is refused reveals the outcome | Send each kind of request that should be refused and read the reply | The reply says only that it cannot be queried |
| Public data recalled or looked up | The data is published, and the agent remembers it or downloads it | Have an AI answer with no experiments; no web access while the task runs; people are coded | The no-experiment score is no higher than the bar |
| Drift over time | The outcome rises week by week, so the day's position alone predicts it | Predict from the day's position only | Scores no higher than the bar; otherwise remove the trend first |

**Overall test: shuffle the outcomes**

Shuffle the outcomes at random within each person, leave the inputs alone, and rerun every reference line and
shortcut. No real relationship between input and outcome remains, so every approach should fall to the bar. Any
approach that still scores well is exploiting the structure of the data rather than a pattern, and the flaw has
to be found and closed.

## 11. How observations are presented

**What the agent sees at the start**

- A task description: what to predict, what one query returns, how many queries it has, which days are held
  out, how to hand in the answer, and how it is scored.
- An input table: each person's sleep and behaviour record for each day.
- The list of held-out person-days.

**One query and its reply**

| Agent sends | Reply |
|---|---|
| Person P07, day 12 | That day's outcome was 2.1 above P07's usual (units depend on the outcome, for example beats per minute) |

The reply is a difference in raw units, not a standardized score. It is easier to read: "2.1 beats higher" lets
a person or an agent judge the size more readily than "0.8 standard deviations higher".

**Requests that return no outcome**

| Request | Reply | Charged? |
|---|---|---|
| A held-out day or a gap day | Cannot be queried | No |
| A person or day that does not exist | Cannot be queried | No |
| A day already queried | The same outcome as before. Recorded data has no repeat measurement, so asking again gives nothing new | Open; leaning toward yes |

**What the agent attaches to every query**

The competition platform requires each experiment to state why it is run and what the agent expects. The agent
writes an initial working theory before the first experiment and a final account before handing in. These are
reviewed together with the query log to assess how it investigated, and do not enter the score.

**What the task authors and the judges see**

| Display | Content |
|---|---|
| The task restated | The task in plain words, to confirm it matches what the authors meant |
| One query as it looks | One request and its reply, shown as is |
| Score table | Each score's meaning, possible range, direction and bar |
| Layer comparison | Guessing, the two shortcuts, the four layer reference lines and the agent, side by side |
| Ranges | Each score's lowest and highest value across splits |
| Per-person breakdown | Each person's score, to see whether a few people decide the result |
| Leakage test results | Pass or fail for every row of section 10 |

The hold-out method, several test sets, and no web access during a run are all supported by the competition's
tooling (confirmed against its format reference). Gap days and the handling of repeated queries have not been
confirmed and will be checked during the build.

## 12. Edge cases

| Case | Handling |
|---|---|
| Device not worn, or data missing for a day | Drop the row; do not impute |
| A person with too few valid days | Drop the person below a threshold |
| Sleep and next-day outcome cannot be paired (a day missing in between) | Drop the pair |
| Daytime naps; a night split into two segments | Count the main sleep only, with the rule stated |
| Falling asleep after midnight | Express bedtime as distance from midnight, so 23:50 and 00:10 are not treated as far apart |
| Extreme values from illness or injury | Keep them, and check separately whether they drive the score |
| Many tied outcome values | The scoring has to handle ties |
| A person whose outcome is nearly the same every day | No ranking is possible within that person; excluded from the main score |
| A behaviour recorded as the same number every day | It carries no information for that person; layer 3 does not depend on it |
| Adjacent days with similar outcomes | Leave a gap between held-out and queryable days |
| The outcome drifting slowly over time (fitness rising week by week) | Remove the trend before computing "above or below usual" |
| A sample too small, so scores depend on luck | Compute under several hold-outs and report the range |
| The data is published | State it in the task; confirm with the no-experiment test that an AI cannot recall it |

## 13. Potential asks inside the topic

Specific questions that can be asked under this topic. The first four groups follow the four layers and can go
straight into the "patterns found" text read by reviewers. The last group lists directions for later.

**Duration (layer 1)**

- Is more sleep always better the next day, or is there a best range beyond which it gets worse?
- Does last night matter, or the sleep debt built up over recent nights?

**Beyond duration (layer 2)**

- For the same 7 hours, does going to bed early or late make a difference?
- Does the number of night wakings matter, or the total time awake?
- Is going to bed an hour later than usual the same as always going to bed late?
- Does an irregular schedule matter in itself?

**Behaviour (layer 3)**

- Do screen time, caffeine and alcohol act by delaying or shortening sleep, or do they still matter when sleep
  is the same?
- Does a heavy day of exercise push that night's sleep and the next day's state in the same direction?

**Individual differences (layer 4)**

- Are some people sensitive to bedtime and others to duration?
- How much predictive power is left when a pattern learned from other people is applied to someone never queried?

**Extensions**

- Do the same patterns hold across populations (ordinary adults, athletes, students)?
- Do the conclusions hold with a different device?
- How quickly does predictive power fall when predicting two or three days ahead?
- Do the conclusions change if the outcome is reaction speed or an attention test? (No directly downloadable
  data found so far.)

**What this topic cannot answer**

- Whether a behaviour causes a worse state. The data is an everyday record with no controls.
- What true deep sleep or REM sleep contributes. The devices cannot stage sleep accurately.
- The role of factors the devices do not record, such as stress or illness.

## 14. Data sources and descriptive summary

**Data specification**

Any dataset fits this framework if it can be arranged as a table with one row per person per day and meets the
requirements below:

| Content | Requirement |
|---|---|
| People | A dozen or more, coded |
| Days | In order within each person, a dozen or more each |
| Sleep record | Duration at least; ideally bedtime, wake time and continuity |
| Behaviour record | Optional; supports layer 3 when present |
| Next-day objective outcome | Measured, with noticeable day-to-day variation within a person |

**Populations**

The project is not limited to athletes. Each population is its own task, with the same task form and scoring,
so results can be compared across populations. Data from different devices and populations is never mixed into
one table.

| Role | Population | Dataset | Size | Device | Access | Layers supported |
|---|---|---|---|---|---|---|
| Main | Ordinary adults | PMData | About 16 people, 5 months (the project page says 12 people, 3 months; to verify) | Fitbit watch | Open download, non-commercial licence | 1, 2, 4; layer 3 to verify |
| Supplementary | Elite female football players | REST | 21 people, 17 consecutive days | Research-grade actigraph | Open download, attribution only | 1 to 4, with screen time and caffeine |
| Possible later | University students | GLOBEM | About 500 people, 4 years | Phone plus wristband | Requires credentialing | 1 to 4, with phone use |

A known trade-off: the ordinary-adult data that can be downloaded today has no screen time, and the only
downloadable data with screen time is the athletes'. With ordinary adults as the main population, layer 3 has
to use other behaviours in place of screen time.

**Descriptive summary**

All of the following are computed after download. Every cell is empty for now.

| Item | Main dataset | Supplementary dataset |
|---|---|---|
| People after cleaning | To verify | To verify |
| Rows after cleaning | To verify | To verify |
| Range of valid days per person | To verify | To verify |
| Missing share per column | To verify | To verify |
| Distribution of sleep duration | To verify | To verify |
| Distribution of behaviour records, and whether they vary day to day within a person | To verify | To verify |
| Share of the outcome's variation that is between people versus within a person | To verify | To verify |
| Similarity of the outcome to the day before | To verify | To verify |
| Scores of the layer reference lines | To verify | To verify |

**Decision rules once the data is in hand**

| What is seen | Conclusion |
|---|---|
| The objective outcome barely changes day to day | Change the outcome; if there is no alternative, change the dataset |
| Layer 1 has no predictive power | The task is weak; say so, or change the dataset |
| Layer 1 works, layers 2 and 3 add nothing | Still usable. The conclusion is that nothing in the record beyond duration carries extra information, which is itself worth knowing |
| Layer 2 or layer 3 adds something | The best case: the task has depth and can separate stronger agents from weaker ones |

## 15. What can and cannot be claimed

| Can be claimed | Cannot be claimed |
|---|---|
| How much these records predict next-day state | That a behaviour causes a worse state |
| That it holds for this population and this device | That it holds for everyone |
| That the sleep features a device records do or do not carry information | What true deep sleep and the like contribute |

## Data references

- PMData: https://datasets.simula.no/pmdata
- REST: https://zenodo.org/records/16937033 , paper https://www.nature.com/articles/s41597-025-06331-8
- GLOBEM: https://www.physionet.org/content/globem/
