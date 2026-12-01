You are studying how lost sleep, and caffeine taken the next morning, change four measurements taken that morning. The people in this study are
invented: each one follows a fixed rule of their own, written for this task and modelled on published sleep
studies. What you learn here describes these rules and is not a fact about real people.

The four measurements are the lists `measures`: median reaction time in milliseconds, glucose that morning before eating,
in millimoles per litre, grip strength in kilograms, and resting heart rate in beats per minute. The people are
the list `people`.

Find out, for each person, which of the four measurements a short night changes at all, in which direction, and
by how much, and what caffeine changes. Do not assume that every measurement responds, that the people respond
alike, or that a short night with caffeine shows you what the short night alone would do.

One experiment sets one night for one person: you name the person, how many hours they sleep, from the hours
the request format allows, where the longest is a full night, and whether they take 160 mg of caffeine the next
morning. The four measurements are taken after the caffeine and before eating. The report gives that person's four measurements that morning. Every measurement carries day-to-day noise, so the same request asked again is a
new night with different numbers, and it costs another experiment. You have {{budget}} experiments.

You must predict the conditions in the list `test_conditions`. Most of them you cannot set; the last one, a full night with caffeine, you can also measure. The list `test_conditions` holds them: each gives the hours
slept, and "+caffeine" marks the ones with caffeine the next morning: {{settings.test_conditions}}. For each
person, each test condition and each measurement, give the change against that person's full night without
caffeine, in the measurement's own units. Give zero where you conclude that nothing changes.

You must also give two yes-or-no answers for each person and each measurement, as 1 or 0. The first: does
lost sleep alone affect it? It counts as affected when its true change after a night with no sleep and no
caffeine is larger than its smallest change that counts, which is that measurement's own day-to-day spread within one person. The second: does caffeine affect it? It counts when
the difference caffeine makes after a night with no sleep is larger than that same size. "No" is a full answer
to either question. The list `smallest_change` gives the size
for each measurement, in the order of `measures`: {{settings.smallest_change}}.

A wrong yes-or-no answer counts against you as much as a predicted change that is off by
{{settings.wrong_claim_cost}} smallest changes. A change that you report where there is none counts against you as much as a real change that you miss. In
your short account, say what you found, what you could not settle, and how sure you are.
