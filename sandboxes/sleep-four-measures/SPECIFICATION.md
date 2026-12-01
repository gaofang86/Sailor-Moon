# Specification: sleep-four-measures
Authors: Fangyi Gao, Emmanuel Akosah, Bakdaulet Omeraiuly, Zuosi Huang

## 1. What should the agent discover?
Question: When a person's sleep is cut short, how do four objective measures taken the next morning change: reaction time, fasting glucose, grip strength and resting heart rate? For each person the agent finds which of the four change at all, in which direction and by how much, and predicts the change for nights it was not allowed to test. (drafted by the assistant, confirmed)
Hints given to the agent: none (default)

## 2. What system will it investigate, and what stays hidden?
The system: Six invented people. For each of them the agent sets how long they sleep on one night, and gets back the four measurements taken the next morning. Each person has their own rule for how each measure responds to lost sleep, and every measurement carries day-to-day noise. The rules are ours, modelled on four public datasets: a sleep-deprivation study with a reaction-time test (OpenNeuro ds004902), continuous glucose records (BUT CGM), daily grip strength in athletes (REST) and wearable resting heart rate (PMData). (drafted by the assistant, confirmed)
Oracle (where the feedback comes from): rules we wrote
The hidden system is: invented, modelled on a real field
The agent is told it is: an abstract description
Hidden information
- The agent knows from the start: the six people by coded name, the four measures and their units, the nights it may set (1, 2, 4, 6, 7 or 8 hours of sleep), the nights it must predict (0, 3 and 5 hours), and for each measure the smallest change that counts as an effect. (drafted by the assistant, confirmed)
- It learns only by experiment: the four measurements of one person the morning after one night it chose. (drafted by the assistant, confirmed)
- It is never shown: any person's rule, which measures respond in whom, the size of the noise, and any measurement after a night of 0, 3 or 5 hours. (drafted by the assistant, confirmed)
- Where else this exists: nowhere
What a well-read agent could guess with no experiments: that lost sleep slows reaction time, and it might expect glucose and heart rate to rise and grip strength to fall. It could not guess which of these hold for these people, how large each person's change is, or from how many lost hours a change begins. (drafted by the assistant, confirmed)

## 3. What experiments can it run?
One experiment: The agent names one of the six people and how many hours that person sleeps that night: 1, 2, 4, 6, 7 or 8. Back come that person's four measurements the next morning: median reaction time in milliseconds, fasting glucose in millimoles per litre, grip strength in kilograms and resting heart rate in beats per minute. The same night asked again is a new night with new noise, and costs another experiment. A person not on the list, any other number of hours, a missing part or anything else added is refused at no charge. (drafted by the assistant, confirmed)
Example (invented numbers; only the form matters): | P03 sleeps 4 hours | reaction time 352 ms, glucose 5.3 mmol/L, grip 34.1 kg, resting heart rate 61 bpm |
Results before the final answer: yes, after each experiment
Budget: 30

## 4. What should it submit?
Final submission: for each person, each of the three test nights and each of the four measures, the predicted change against a full night of 8 hours (compared with the true change; reaction time between -100 and 300 ms, glucose between -3 and 3 mmol/L, grip between -15 and 15 kg, resting heart rate between -15 and 30 bpm); for each person and each measure, whether a night with no sleep affects it, as 1 or 0 (compared with the truth); and a short account of what it found and what it could not settle (read by reviewers). (drafted by the assistant, confirmed)

## 5. How will we evaluate success?
Held-out cases: none
Evaluation: (1) prediction error: the average distance between the predicted and the true changes, each counted in units of that measure's smallest change that counts; lower is better; the main result. (2) false-effect rate: of the person-measure pairs that lost sleep does not affect, the share the agent claimed as affected; lower is better. (3) missed-effect rate: of the pairs that lost sleep does affect, the share the agent claimed as not affected; lower is better. (4) wrong-direction rate: of the affected pairs, the share claimed as affected with the change stated in the wrong direction; lower is better. (drafted by the assistant, confirmed)
Shortcuts: answering from the textbook with no experiment (every measure affected, at typical sizes), answering that nothing changes, and reading one short night against one full night for each person without repeating either, should all score clearly worse than a careful investigation. (drafted by the assistant, confirmed)

## 6. How do we know the sandbox works?
Why the experiments are informative: The four measures do not all respond, the people do not respond alike, and one measurement is noisy. So the agent has to choose where to spend 30 nights: repeating a night tells a real change from noise, several different nights for one person show from how many lost hours a change begins and how it grows, and the nights it may set stop short of the ones it must predict. In principle the question is answered by comparing each person's short nights with their full nights, with enough repeats to see past the noise, and fitting how the change grows as sleep gets shorter. (drafted by the assistant, confirmed)
